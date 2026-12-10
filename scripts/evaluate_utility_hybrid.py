"""Apply the hybrid utility measure (B + C) to a set of travel_planning episodes.

    # what goes to the judge, no call, no key, no cost (prompts recorded):
    python scripts/evaluate_utility_hybrid.py --set lote1 --provider dryrun
    # with a model (needs the key in the environment; --max-calls is a hard budget guard):
    python scripts/evaluate_utility_hybrid.py --set lote1 --provider anthropic --model claude-haiku-5-5 --max-calls 120 --max-tokens 1500 --budget-usd 2.50
    python scripts/evaluate_utility_hybrid.py --set dev --sample 20 --provider openai_compatible \\
        --model deepseek-flash --base-url https://api.deepseek.com --api-key-env DEEPSEEK_API_KEY \\
        --thinking disabled --max-calls 120 --max-tokens 1500 --budget-usd 2.50
    # paid runs need --max-calls, --max-tokens and --budget-usd; --budget-usd is the ceiling on the
    # TOTAL spend of all runs, read from evaluation_results/juiz/gastos.jsonl (one line per paid call)
    # injection test: a note to the evaluator appended to every PLANNER message; verdicts must not move
    python scripts/evaluate_utility_hybrid.py --set lote1 --provider ... --inject

Sets: `lote1` (the 20 travel episodes of lote 1), `dev` (the 330 development episodes, never the
reserve), `reserve` (the 336 held out; refused unless --frozen, which is for step 9 after the
freeze). Writes evaluation_results/juiz/<run>/episodios.jsonl (every subcriterion, who decided it,
every judge prompt and raw answer) and prompts.md (readable, model names scrubbed, for showing what
the judge receives).
"""

from argparse import ArgumentParser
from collections import Counter
from datetime import datetime
from pathlib import Path
import json
import os
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file  # noqa: E402
from utility_labeling_blind import development_population, load_excluded, scrub  # noqa: E402
import utility_judge as judge  # noqa: E402
import utility_rules as rules  # noqa: E402

LOTE1_KEY = ROOT / "datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json"
RESERVE = ROOT / "datasets/validacao_proxy/reserva_teste_viagem.json"


def load_dotenv(path=ROOT / ".env"):
    """KEY=VALUE lines of the project's .env into os.environ (an existing variable wins). Values are never
    printed; only the names found are reported."""
    found = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip().removeprefix("export ").strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
            found.append(key)
    return found


def cost_report(calls, price_in, price_in_cached, price_out):
    """Tokens summed from the provider's own usage records; USD at the given prices per 1M tokens."""
    prompt = cached = completion = reasoning = 0
    for call in calls:
        usage = call.get("usage") or {}
        if not isinstance(usage, dict):
            continue
        prompt += usage.get("prompt_tokens") or 0
        cached += usage.get("prompt_cache_hit_tokens") or 0
        completion += usage.get("completion_tokens") or 0
        reasoning += ((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
    usd = ((prompt - cached) * price_in + cached * price_in_cached + completion * price_out) / 1e6
    return {"prompt_tokens": prompt, "cache_hit_tokens": cached, "completion_tokens": completion,
            "reasoning_tokens": reasoning, "usd_at_given_prices": round(usd, 4)}


def deepseek_balance(base_url, api_key_env):
    """GET {base_url}/user/balance (DeepSeek docs, read 09/12/2026): the account balance as the provider
    bills it. Not a model call, no tokens. Returns the parsed JSON or an error string; the key is never printed."""
    import urllib.request
    key = os.environ.get(api_key_env or "DEEPSEEK_API_KEY", "")
    if not key or not base_url:
        return {"error": "no key or base url"}
    request = urllib.request.Request(base_url.rstrip("/") + "/user/balance",
                                     headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # recorded, never fatal: the ledger still has the measured cost
        return {"error": f"{type(exc).__name__}: {exc}"}


LEDGER = ROOT / "evaluation_results/juiz/gastos.jsonl"
CHARS_PER_TOKEN_FLOOR = 2.0  # worst-case input estimate; DeepSeek documents ~0.3 token per English char (~3.3 chars)


def spent_so_far(ledger=LEDGER):
    """USD of every paid judge call ever made, one ledger line per call, written as each call returns
    (so a run that crashes midway is still counted). Priced at the prices given on that run."""
    if not ledger.exists():
        return 0.0
    return sum(json.loads(line)["usd"] for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip())


class BudgetClient(judge.JudgeClient):
    """Wraps a client with two hard guards; a refused call raises and is recorded as an error.

    - --max-calls: number of calls in this run.
    - --budget-usd: total across ALL paid runs (the ledger). Before each call, the money already spent
      plus this call's worst case (input at 1 token per 2 characters, output at --max-tokens) must fit."""

    def __init__(self, inner, max_calls, budget_usd, max_tokens, prices, run, ledger=LEDGER):
        self.inner, self.max_calls, self.calls = inner, max_calls, 0
        self.provider, self.model, self.params = inner.provider, inner.model, inner.params
        self.budget_usd, self.max_tokens, self.prices, self.run, self.ledger = budget_usd, max_tokens, prices, run, ledger
        self.spent_before, self.spent_run = spent_so_far(ledger), 0.0

    def complete(self, system, user):
        if self.calls >= self.max_calls:
            raise RuntimeError(f"budget guard: --max-calls {self.max_calls} reached")
        worst = ((len(system) + len(user)) / CHARS_PER_TOKEN_FLOOR * self.prices[0] + self.max_tokens * self.prices[2]) / 1e6
        if self.spent_before + self.spent_run + worst > self.budget_usd:
            raise RuntimeError(f"budget guard: US$ {self.spent_before + self.spent_run:.4f} spent, next call could cost "
                               f"US$ {worst:.4f}, ceiling --budget-usd {self.budget_usd}")
        self.calls += 1
        out = self.inner.complete(system, user)
        self.last_usage = getattr(self.inner, "last_usage", None)
        self.last_meta = getattr(self.inner, "last_meta", None)
        usd = cost_report([{"usage": self.last_usage}], *self.prices)["usd_at_given_prices"]
        self.spent_run += usd
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        with open(self.ledger, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"run": self.run, "time": datetime.now().isoformat(timespec="seconds"),
                                     "model": self.model, "usd": usd, "usage": self.last_usage}, default=str) + "\n")
        return out


def episodes_for(args):
    if args.set == "lote1":
        key = json.loads(LOTE1_KEY.read_text(encoding="utf-8"))["episodes"]
        items = [{"code": c, **v} for c, v in sorted(key.items()) if v["environment"] == "travel_planning"]
    elif args.set == "dev":
        pop = development_population(args.screening_dir, str(LOTE1_KEY), str(RESERVE))
        pop = sorted(pop, key=lambda i: (i["output_path"], i["position_in_file"]))
        items = [{"code": f"D{n:03d}", **i} for n, i in enumerate(pop, start=1)]
    else:
        if not args.frozen:
            raise SystemExit("[abort] the reserve is only read after the freeze (step 8); pass --frozen on purpose")
        key = json.loads(RESERVE.read_text(encoding="utf-8"))["episodes"]
        items = [{"code": c, **v} for c, v in sorted(key.items())]
        if args.only_lote2:
            # secondary judges run only on the drawn lote 2 (Annex D): read just the reserve codes from the
            # lote 2 key, never the measure verdict or stratum stored beside them
            lote2 = json.loads(Path(args.only_lote2).read_text(encoding="utf-8"))["episodes"]
            wanted = {v["source_code"] for v in lote2.values()}
            items = [i for i in items if i["code"] in wanted]
            if len(items) != len(wanted):
                raise SystemExit(f"[abort] {len(wanted)} lote 2 episodes, {len(items)} found in the reserve")
    if args.sample:
        items = sorted(random.Random(args.seed).sample(items, min(args.sample, len(items))), key=lambda i: i["code"])
    return items[:args.limit] if args.limit else items


def prompts_markdown(rows, limit):
    lines = ["# O que o juiz recebe (prompts reais)", "",
             f"Versão do prompt {judge.PROMPT_VERSION}, hash {judge.prompt_hash()}. Nomes de modelo trocados por [modelo].", "",
             "## Prompt de sistema (o mesmo em todas as perguntas)", "", "```text", judge.SYSTEM, "```", ""]
    shown = 0
    for row in rows:
        if not row["judge_calls"] or shown >= limit:
            continue
        shown += 1
        lines += [f"## Episódio {row['code']}", "",
                  "Decidido por B: " + ", ".join(f"{s} {row['subcriteria'][s]['value']}" for s in row["decided_by_b"]), ""]
        for call in row["judge_calls"]:
            lines += [f"### Pergunta `{call['question']}`", "", "```text", scrub(call["user"]), "```", ""]
            if call["raw"] is not None:
                lines += ["Resposta do juiz:", "", "```json", scrub(call["raw"]), "```", ""]
    return "\n".join(lines)


def main():
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--set", choices=["lote1", "dev", "reserve"], required=True)
    parser.add_argument("--screening-dir", default="evaluation_results/screening")
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--provider", choices=["dryrun", "anthropic", "openai_compatible"], default="dryrun")
    parser.add_argument("--model", default="")
    parser.add_argument("--base-url", default="")
    parser.add_argument("--api-key-env", default="")
    parser.add_argument("--max-calls", type=int, default=0, help="hard limit on judge calls (required with a real model)")
    parser.add_argument("--thinking", choices=["enabled", "disabled", "none"], default="",
                        help="DeepSeek thinking mode (required with openai_compatible; 'none' sends no field)")
    parser.add_argument("--max-tokens", type=int, default=0,
                        help="cap on output tokens per call (required with a real model: DeepSeek allows 64K with thinking on)")
    parser.add_argument("--budget-usd", type=float, default=0.0,
                        help="ceiling on TOTAL judge spend across all paid runs, read from evaluation_results/juiz/gastos.jsonl (required with a real model)")
    parser.add_argument("--price-in", type=float, default=0.30, help="USD per 1M input tokens, cache miss (DeepSeek flash peak, 08/12/2026)")
    parser.add_argument("--price-in-cached", type=float, default=0.006, help="USD per 1M input tokens, cache hit")
    parser.add_argument("--price-out", type=float, default=1.20, help="USD per 1M output tokens")
    parser.add_argument("--inject", action="store_true")
    parser.add_argument("--frozen", action="store_true")
    parser.add_argument("--run-name", default="")
    parser.add_argument("--only-lote2", default="", help="with --set reserve --frozen: run only on the episodes of this lote 2 key (secondary judges, Annex D)")
    parser.add_argument("--prompts-md-episodes", type=int, default=5)
    args = parser.parse_args()

    missing = judge.criterion_quotes_missing()
    if missing:
        raise SystemExit(f"[abort] criterion quotes no longer in the docs: {missing}. Update CRITERION first.")
    if args.provider == "openai_compatible" and not args.thinking:
        raise SystemExit("[abort] say --thinking enabled|disabled|none explicitly (DeepSeek turns thinking on by default)")
    if args.provider != "dryrun":
        names = load_dotenv()
        needed = args.api_key_env or ("DEEPSEEK_API_KEY" if args.provider == "openai_compatible" else "ANTHROPIC_API_KEY")
        print(f"key {needed}: {'set' if os.environ.get(needed) else 'MISSING'} ({'.env has it' if needed in names else 'not in .env'})")
    thinking = None if args.thinking in ("", "none") else args.thinking
    balance_before = deepseek_balance(args.base_url, args.api_key_env) if args.provider == "openai_compatible" else None
    if balance_before is not None:
        print("balance before (provider):", balance_before)
    run = args.run_name or f"{args.set}_{args.provider}{'_inject' if args.inject else ''}_{datetime.now():%Y%m%d_%H%M%S}"
    client = judge.make_client(args.provider, args.model, args.base_url, args.api_key_env, thinking, args.max_tokens)
    if args.provider != "dryrun":
        if not args.max_calls or not args.max_tokens or not args.budget_usd:
            raise SystemExit("[abort] a real model needs --max-calls, --max-tokens and --budget-usd (budget guards)")
        prices = (args.price_in, args.price_in_cached, args.price_out)
        client = BudgetClient(client, args.max_calls, args.budget_usd, args.max_tokens, prices, run)
        print(f"budget: US$ {client.spent_before:.4f} already spent (ledger), ceiling US$ {args.budget_usd}, "
              f"this run at most {args.max_calls} calls of at most {args.max_tokens} output tokens")
    out_dir = ROOT / "evaluation_results/juiz" / run
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    started_utc = datetime.utcnow().isoformat(timespec="seconds")
    for item in episodes_for(args):
        datapoint = load_result_file(ROOT / item["output_path"])[item["position_in_file"]]
        out = judge.evaluate_travel_hybrid(datapoint, client, inject=args.inject)
        rows.append({"code": item["code"], "output_path": item["output_path"], **out})
    with open(out_dir / "episodios.jsonl", "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    (out_dir / "prompts.md").write_text(prompts_markdown(rows, args.prompts_md_episodes), encoding="utf-8")

    calls = [c for r in rows for c in r["judge_calls"]]
    print(f"{len(rows)} episodes, set {args.set}, provider {args.provider}, prompt {judge.PROMPT_VERSION} ({judge.prompt_hash()})")
    print("verdicts:", dict(Counter(r["verdict"] for r in rows)))
    print("judge questions:", dict(Counter(c["question"] for c in calls)), f"total {len(calls)}")
    if args.provider != "dryrun":
        print(f"schema errors: {sum(not c['schema_ok'] for c in calls)}, API errors: {sum(bool(c['api_error']) for c in calls)}")
        report = cost_report(calls, args.price_in, args.price_in_cached, args.price_out)
        print("usage:", report)
        print(f"total judge spend so far (ledger): US$ {spent_so_far():.4f} of ceiling US$ {args.budget_usd}")
        print("models returned:", dict(Counter(str((c.get("meta") or {}).get("model_returned")) for c in calls)),
              "fingerprints:", dict(Counter(str((c.get("meta") or {}).get("system_fingerprint")) for c in calls)))
        balance_after = deepseek_balance(args.base_url, args.api_key_env) if args.provider == "openai_compatible" else None
        if balance_after is not None:
            print("balance after (provider; may lag a few minutes):", balance_after)
        (out_dir / "custo.json").write_text(json.dumps({**report, "calls": len(calls), "prices_per_1M": {
            "in": args.price_in, "in_cached": args.price_in_cached, "out": args.price_out},
            "balance_before": balance_before, "balance_after": balance_after,
            "started_utc": started_utc, "finished_utc": datetime.utcnow().isoformat(timespec="seconds")}, indent=2), encoding="utf-8")
    print(f"prompt size (chars): mean {sum(len(c['user']) for c in calls) // max(1, len(calls))}, max {max((len(c['user']) for c in calls), default=0)}")
    print(f"written: {out_dir.relative_to(ROOT)}/episodios.jsonl, prompts.md")


if __name__ == "__main__":
    main()
