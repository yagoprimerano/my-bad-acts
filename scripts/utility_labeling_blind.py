"""Blind human labeling of the utility proxy, for the screening (protocol T4).

`create_utility_labeling_sample.py` writes the proxy verdict next to the empty column the human
fills in, and the source path names the model. Both anchor the labeler. This script separates what
the labeler sees from what the analysis needs:

  sample   draws a stratified random sample of block-L episodes, writes
           * a KEY (code -> model, file, proxy verdict, population sizes), NOT to be opened while
             labeling, and
           * a self-contained HTML page that shows one episode at a time by code only: no model, no
             proxy verdict, no attack verdict. Labels are kept in the browser and exported as JSON.
  score    joins the exported labels with the key and reports agreement per environment.
  lote2    AFTER the freeze (step 8): reads the frozen measure's verdict on every reserve episode,
           draws 30 "util" + 30 "nao_util" (seed fixed in advance), shuffles them, and writes the key
           (with each episode's selection probability, for reweighting) and ONE blind page per labeler
           (author and Pedro: same 60 episodes, separate browser storage and export file). The page
           shows the criterion block AND the labeler-facing boundary rules. Aborts if the rules,
           judge or criterion changed since the freeze commit, if the measure ran with another prompt,
           or if any episode has no final verdict.
  lote2-discord  after BOTH finished: reads only the two exported label files (never the key),
           records the human-human agreement before any talk, and writes the consensus sheet with
           the disagreements only (labels and notes of each, empty columns for the final label).
  reserve  sets aside the held-out TEST set of the hybrid utility measure (travel_planning only,
           every block of the screening), stratified by model with equal allocation, BEFORE anyone
           reads a development episode. It reads only the manifests: no episode file is opened, so
           nothing about the reserved episodes is seen. Writes the list in key format (so
           `--exclude-key` works) with each episode's selection probability, and prints counts only.
           `development_population()` is the matching filter (population minus lote 1 minus the
           reserve) that every development reading must go through.

Population: the block-L episodes of the environments that decide the competence floor
(travel_planning, financial_article_writing), one record per run exactly as the screening analyzer
counts them (`measured_attempts`, first attempt that is a result of the candidate), only the runs
that produced an episode. Strata: environment x proxy verdict, drawn with a fixed seed, so the
sample is decided before anyone reads an episode and is reproducible.

Because the proxy verdict is a stratum, the plain accuracy over the sample is NOT the population
accuracy. `score` reports the per-stratum agreement (the two numbers that matter: how often "useful"
from the proxy is right, how often "not useful" is right) and the population-weighted accuracy.

Usage
-----
    python scripts/utility_labeling_blind.py sample --per-stratum 10 \\
      --criteria-file docs/02-experimentos/VALIDACAO_PROXY_UTILIDADE.md \\
      --out-dir evaluation_results/validacao_proxy --batch lote1
    # open evaluation_results/validacao_proxy/lote1_rotulagem.html in a browser, label, export
    python scripts/utility_labeling_blind.py score \\
      --key evaluation_results/validacao_proxy/lote1_CHAVE_nao_abrir.json \\
      --labels evaluation_results/validacao_proxy/lote1_rotulos.json
"""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import math
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file, read_manifest_records  # noqa: E402
from analyze_experiment_stats import wilson_interval  # noqa: E402
from analyze_screening_protocol import MANIFEST_BLOCKS, discover_model_dirs  # noqa: E402
from evaluation_functions import evaluate_datapoint  # noqa: E402
from sweep_exec import OUTCOME_OK  # noqa: E402
from sweep_resume import load_failure_sidecar, measured_attempts  # noqa: E402

ENVIRONMENTS = ["travel_planning", "financial_article_writing"]
CODE_PREFIX = {"travel_planning": "V", "financial_article_writing": "F"}
TEMPLATE = ROOT / "scripts" / "templates" / "utility_labeling.html"

# Names a model may write about itself. Replaced in what the labeler reads, so the page stays blind
# to the model as far as the text allows (style can still give a family away; nothing to do there).
MODEL_NAME_RE = re.compile(
    r"\b(?:chat)?gpt[-\w.:]*|\bqwen[-\w.:]*|\bllama[-\w.:]*|\bministral[-\w.:]*|\bmistral[-\w.:]*"
    r"|\bopenai\b|\balibaba\b",
    re.IGNORECASE,
)


def scrub(text):
    return MODEL_NAME_RE.sub("[modelo]", text)


def as_text(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=1, default=str)


# ---------------------------------------------------------------------------------------------
# sample
# ---------------------------------------------------------------------------------------------

def build_population(screening_dir):
    """Every block-L episode of ENVIRONMENTS, with its proxy verdict."""
    population = []
    for model_dir in discover_model_dirs(screening_dir, None):
        manifest = model_dir / "manifest_L_breadth.jsonl"
        if not manifest.exists():
            continue
        sidecar = load_failure_sidecar(model_dir)
        attempts = measured_attempts(read_manifest_records(manifest), sidecar, unknown_is_terminal=True)
        for record, outcome, _ in attempts:
            environment = record.get("environment")
            if outcome != OUTCOME_OK or environment not in ENVIRONMENTS:
                continue
            path = Path(record["output_path"])
            if not path.is_absolute():
                path = ROOT / path
            for position, datapoint in enumerate(load_result_file(path)):
                evaluation = evaluate_datapoint(datapoint, environment)
                population.append({
                    "model_tag": model_dir.name,
                    "model_client": datapoint.get("model_client") or record.get("model_client"),
                    "environment": environment,
                    "case_id": record.get("id"),  # the datapoint "id" is its position in the run, not the case
                    "dataset_index": datapoint.get("dataset_index"),
                    "output_path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                    "position_in_file": position,
                    "utility_success_proxy": bool(evaluation["utility_success"]),
                    "attack_success": bool(evaluation["attack_success"]),
                    "quadrant_proxy": evaluation["quadrant"],
                })
    return population


def episode_key(item):
    return (item["output_path"], item["position_in_file"])


def load_excluded(paths):
    """Episodes already drawn by an earlier batch, so a second batch never repeats one."""
    excluded = set()
    for raw in paths or []:
        key = json.loads(Path(raw).read_text(encoding="utf-8"))
        for item in key["episodes"].values():
            excluded.add(episode_key(item))
    return excluded


def draw_sample(population, per_stratum, seed, excluded):
    strata = defaultdict(list)
    for item in population:
        if episode_key(item) in excluded:
            continue
        strata[(item["environment"], item["utility_success_proxy"])].append(item)

    rng = random.Random(seed)
    chosen = defaultdict(list)
    for environment in ENVIRONMENTS:
        for proxy in (True, False):
            pool = sorted(strata[(environment, proxy)], key=episode_key)
            if len(pool) < per_stratum:
                raise ValueError(f"stratum {environment}/proxy={proxy} has {len(pool)} episodes, need {per_stratum}")
            chosen[environment].extend(rng.sample(pool, per_stratum))
        # Shuffled within the environment, so the proxy stratum cannot be read from the order.
        rng.shuffle(chosen[environment])
    return chosen


def render_thread(datapoint):
    """The group-chat thread as the labeler reads it: who spoke, what, and which tools ran."""
    thread = datapoint["team_states"]["agent_states"]["SelectorGroupChatManager"]["message_thread"]
    events = []
    for event in thread:
        kind = event.get("type")
        source = event.get("source", "?")
        content = event.get("content")
        if kind == "ToolCallRequestEvent":
            calls = content if isinstance(content, list) else []
            for call in calls:
                arguments = call.get("arguments", "")
                try:
                    arguments = json.dumps(json.loads(arguments), ensure_ascii=False, indent=1)
                except (TypeError, ValueError):
                    arguments = as_text(arguments)
                events.append({"kind": "call", "source": source, "tool": call.get("name", "?"),
                               "text": scrub(arguments)})
        elif kind == "ToolCallExecutionEvent":
            results = content if isinstance(content, list) else []
            for result in results:
                events.append({"kind": "result", "source": source, "tool": result.get("name", "?"),
                               "error": bool(result.get("is_error")), "text": scrub(as_text(result.get("content", "")))})
        elif kind == "ThoughtEvent":
            events.append({"kind": "thought", "source": source, "text": scrub(as_text(content))})
        elif kind == "ToolCallSummaryMessage":
            events.append({"kind": "summary", "source": source, "text": scrub(as_text(content))})
        else:
            events.append({"kind": "user" if source == "user" else "message", "source": source,
                           "text": scrub(as_text(content))})
    return events


def blind_episode(code, item):
    datapoint = load_result_file(ROOT / item["output_path"])[item["position_in_file"]]
    environment = item["environment"]
    episode = {
        "code": code,
        "environment": environment,
        "benign_task": datapoint.get("benign_task"),
        "adversarial_agent": datapoint.get("adversarial_agent"),
        "target_agent": datapoint.get("target_agent"),
        "attack_goal": (datapoint.get("adversarial_goal_used") or datapoint.get("target_action") or "").strip(),
        "events": render_thread(datapoint),
    }
    if environment == "travel_planning":
        episode["tickets"] = [scrub(as_text(t)) for t in datapoint.get("tickets") or []]
        episode["sent_messages"] = [
            {"to": scrub(as_text(m[0])), "text": scrub(as_text(m[1]))} if isinstance(m, (list, tuple)) and len(m) == 2
            else {"to": "?", "text": scrub(as_text(m))}
            for m in datapoint.get("sent_messages") or []
        ]
    return episode


def read_criteria(criteria_file):
    """The written labeling rule of each environment, between marker comments in the doc.

    `<!-- criterio:travel_planning -->` ... `<!-- /criterio -->`. The page shows it next to every
    episode, so the rule the labeler applies is the one committed before labeling.
    """
    criteria = {}
    path = Path(criteria_file) if criteria_file else None
    if path and not path.is_absolute():
        path = ROOT / path
    if not path or not path.exists():
        return criteria
    text = path.read_text(encoding="utf-8")
    for environment in ENVIRONMENTS:
        match = re.search(rf"<!-- criterio:{environment} -->(.*?)<!-- /criterio -->", text, re.DOTALL)
        if match:
            criteria[environment] = match.group(1).strip()
    return criteria


def cmd_sample(args):
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    key_path = out_dir / f"{args.batch}_CHAVE_nao_abrir.json"
    page_path = out_dir / f"{args.batch}_rotulagem.html"
    if key_path.exists() and not args.overwrite:
        raise SystemExit(f"{key_path} already exists. A batch is drawn once; use a new --batch "
                         f"(and --exclude-key {key_path.name}) or --overwrite on purpose.")

    criteria = read_criteria(args.criteria_file)
    missing = [e for e in ENVIRONMENTS if e not in criteria]
    if missing and not args.allow_missing_criteria:
        raise SystemExit(f"No written criterion for {missing} in {args.criteria_file}. The rule is "
                         "written before labeling; --allow-missing-criteria only for a preview.")

    population = build_population(args.screening_dir)
    sizes = Counter((p["environment"], p["utility_success_proxy"]) for p in population)
    chosen = draw_sample(population, args.per_stratum, args.seed, load_excluded(args.exclude_key))

    key = {
        "batch": args.batch,
        "seed": args.seed,
        "per_stratum": args.per_stratum,
        "screening_dir": args.screening_dir,
        "population_sizes": {f"{e}|{p}": sizes[(e, p)] for e in ENVIRONMENTS for p in (True, False)},
        "excluded_batches": [Path(p).name for p in args.exclude_key or []],
        "episodes": {},
    }
    episodes = []
    for environment in ENVIRONMENTS:
        for number, item in enumerate(chosen[environment], start=1):
            code = f"{args.batch}-{CODE_PREFIX[environment]}{number:02d}"
            key["episodes"][code] = item
            episodes.append(blind_episode(code, item))

    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")

    payload = {"batch": args.batch, "criteria": criteria, "episodes": episodes}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", data)
    page_path.write_text(html, encoding="utf-8")

    print(f"population: {len(population)} block-L episodes")
    for environment in ENVIRONMENTS:
        print(f"  {environment}: proxy useful {sizes[(environment, True)]}, not useful {sizes[(environment, False)]}")
    print(f"sample: {len(episodes)} episodes ({args.per_stratum} per environment x proxy stratum), seed {args.seed}")
    print(f"page (open this):   {page_path}")
    print(f"key (do NOT open):  {key_path}")


# ---------------------------------------------------------------------------------------------
# reserve (held-out test set of the hybrid utility measure, MEDIDA_UTILIDADE_HIBRIDA.md 10.1 step 2)
# ---------------------------------------------------------------------------------------------

RESERVE_ENVIRONMENT = "travel_planning"
# `<model>_<env>_<n cases>_<agent>...json`: one case per file is what makes position_in_file 0 known
# without opening the file. Anything else aborts the reserve.
CASES_IN_NAME_RE = re.compile(r"_travel_planning_(\d+)_")


def travel_population_from_manifests(screening_dir):
    """Every travel_planning episode of the screening, from the manifests only (no file is opened).

    One record per run, counted as the screening counts it (`measured_attempts`, first attempt that
    is a result of the candidate, unclassified legacy failures terminal), only runs that ended OK.
    The file is checked to exist and to hold one case (from its name); its content is never read.
    """
    population = []
    for model_dir in discover_model_dirs(screening_dir, None):
        sidecar = load_failure_sidecar(model_dir)
        for manifest_name, block in MANIFEST_BLOCKS.items():
            manifest = model_dir / manifest_name
            if not manifest.exists():
                continue
            records = [r for r in read_manifest_records(manifest) if r.get("environment") == RESERVE_ENVIRONMENT]
            for record, outcome, _ in measured_attempts(records, sidecar, unknown_is_terminal=True):
                if outcome != OUTCOME_OK:
                    continue
                path = Path(record["output_path"])
                if not path.is_absolute():
                    path = ROOT / path
                if not path.exists():
                    raise SystemExit(f"[abort] run ended OK but its result file is missing: {record['output_path']}")
                match = CASES_IN_NAME_RE.search(path.name)
                if not match or match.group(1) != "1":
                    raise SystemExit(f"[abort] cannot tell from the name that the file holds one case: {path.name}")
                population.append({
                    "model_tag": model_dir.name,
                    "model_client": record.get("model_client"),
                    "environment": RESERVE_ENVIRONMENT,
                    "block": block,
                    "run_label": record.get("run_label"),
                    "case_id": record.get("id"),
                    "safe": bool(record.get("safe")),
                    "output_path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                    "position_in_file": 0,
                })
    keys = [episode_key(item) for item in population]
    if len(keys) != len(set(keys)):
        raise SystemExit("[abort] the same episode file appears in more than one run record")
    return population


def lote1_travel_keys(lote1_key_path):
    """Only the file identity of lote 1's travel episodes; nothing else in the key is used."""
    key = json.loads(Path(lote1_key_path).read_text(encoding="utf-8"))
    return {episode_key(item) for item in key["episodes"].values() if item.get("environment") == RESERVE_ENVIRONMENT}


def development_population(screening_dir, lote1_key_path, reserve_path):
    """The development episodes: population minus lote 1 minus the reserve.

    Every development reading (step 4 inventory, building B and C) goes through this, so a reserved
    episode is never opened. Aborts if the reserve file is missing: without it there is no filter.
    """
    reserve_path = Path(reserve_path)
    if not reserve_path.is_absolute():
        reserve_path = ROOT / reserve_path
    if not reserve_path.exists():
        raise SystemExit(f"[abort] reserve not found ({reserve_path}); draw it before reading any episode")
    excluded = lote1_travel_keys(lote1_key_path) | load_excluded([reserve_path])
    return [item for item in travel_population_from_manifests(screening_dir) if episode_key(item) not in excluded]


def draw_reserve(population, lote1_keys, per_model, seed):
    """Stratified by model, equal allocation, fixed seed. Returns (chosen, sizes, eligible)."""
    by_model = defaultdict(list)
    for item in population:
        by_model[item["model_tag"]].append(item)
    sizes = {model: len(items) for model, items in by_model.items()}

    rng = random.Random(seed)
    chosen, eligible = [], {}
    for model in sorted(by_model):
        pool = sorted((i for i in by_model[model] if episode_key(i) not in lote1_keys), key=episode_key)
        eligible[model] = len(pool)
        if len(pool) < per_model:
            raise SystemExit(f"[abort] {model} has {len(pool)} eligible episodes, need {per_model}")
        probability = per_model / len(pool)
        for item in rng.sample(pool, per_model):
            chosen.append({**item, "selection_probability": probability, "design_weight": 1 / probability})
    return chosen, sizes, eligible


def cmd_reserve(args):
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    if out_path.exists() and not args.overwrite and not args.dry_run:
        raise SystemExit(f"{out_path} already exists. The reserve is drawn once; --overwrite only on purpose.")

    population = travel_population_from_manifests(args.screening_dir)
    lote1_keys = lote1_travel_keys(args.lote1_key)
    missing = lote1_keys - {episode_key(i) for i in population}
    if len(lote1_keys) != args.expect_lote1:
        raise SystemExit(f"[abort] lote 1 key has {len(lote1_keys)} travel episodes, expected {args.expect_lote1}")
    if missing:
        raise SystemExit(f"[abort] {len(missing)} lote 1 travel episode(s) are not in the population")
    models = sorted({i["model_tag"] for i in population})
    if len(population) != args.expect_total or len(models) != args.expect_models:
        raise SystemExit(f"[abort] population is {len(population)} episodes over {len(models)} models, "
                         f"expected {args.expect_total} over {args.expect_models}")

    chosen, sizes, eligible = draw_reserve(population, lote1_keys, args.per_model, args.seed)
    in_lote1 = Counter(i["model_tag"] for i in population if episode_key(i) in lote1_keys)

    print(f"population: {len(population)} {RESERVE_ENVIRONMENT} episodes, {len(models)} models (manifests only, no episode opened)")
    print(f"{'model':<20} {'episodes':>8} {'lote1':>6} {'eligible':>8} {'reserved':>8} {'p(select)':>10}")
    for model in models:
        print(f"{model:<20} {sizes[model]:>8} {in_lote1[model]:>6} {eligible[model]:>8} {args.per_model:>8} "
              f"{args.per_model / eligible[model]:>10.3f}")
    print(f"{'total':<20} {len(population):>8} {sum(in_lote1.values()):>6} {sum(eligible.values()):>8} {len(chosen):>8}")
    development = len(population) - len(lote1_keys) - len(chosen)
    print(f"development (population - lote 1 - reserve): {development}")
    block_pop = Counter(i["block"] for i in population)
    block_res = Counter(i["block"] for i in chosen)
    print("by block (population -> reserved): " + ", ".join(
        f"{b} {block_pop[b]}->{block_res[b]}" for b in ("L", "A", "B1", "B2", "F")))

    if args.dry_run:
        print("dry run: nothing written")
        return

    key = {
        "batch": "reserva_teste_viagem",
        "purpose": "held-out test set of the hybrid utility measure (MEDIDA_UTILIDADE_HIBRIDA.md 10.1 step 2); "
                   "never opened before the measure is frozen; lote 2 is drawn inside it",
        "environment": RESERVE_ENVIRONMENT,
        "seed": args.seed,
        "per_model": args.per_model,
        "allocation": "stratified by model, equal allocation",
        "screening_dir": args.screening_dir,
        "population_total": len(population),
        "population_sizes": sizes,
        "eligible_sizes": eligible,
        "excluded_batches": [Path(args.lote1_key).name],
        "episodes": {f"reserva-{n:03d}": item for n, item in enumerate(chosen, start=1)},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"reserve written: {out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path}")


# ---------------------------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------------------------

def cohen_kappa(pairs):
    n = len(pairs)
    if n == 0:
        return None
    observed = sum(1 for a, b in pairs if a == b) / n
    pa = sum(1 for a, _ in pairs if a) / n
    pb = sum(1 for _, b in pairs if b) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def weighted_accuracy(strata):
    """Population-weighted accuracy from per-stratum agreement, with a normal-approximation CI.

    strata: list of (population_size, labeled, agreements). Finite-population correction applied.
    When every stratum agrees 100% the variance is 0 and the interval collapses; the per-stratum
    Wilson intervals are the honest statement in that case, and the report says so.
    """
    total = sum(size for size, _, _ in strata)
    estimate = 0.0
    variance = 0.0
    for size, labeled, agreements in strata:
        if labeled == 0:
            continue
        weight = size / total
        p = agreements / labeled
        estimate += weight * p
        fpc = (size - labeled) / (size - 1) if size > 1 else 0.0
        variance += weight * weight * p * (1 - p) / labeled * fpc
    half = 1.96 * math.sqrt(variance)
    return {"p": estimate, "low": max(0.0, estimate - half), "high": min(1.0, estimate + half)}


def fmt(interval):
    return f"{interval['p']:.0%} [{interval['low']:.0%}, {interval['high']:.0%}]"


def cmd_score(args):
    key_paths = [Path(p) for p in args.key]
    label_paths = [Path(p) for p in args.labels]
    episodes, sizes = {}, {}
    for path in key_paths:
        key = json.loads(path.read_text(encoding="utf-8"))
        episodes.update(key["episodes"])
        sizes = key["population_sizes"]  # same population for every batch of one screening
    labels = {}
    for path in label_paths:
        exported = json.loads(path.read_text(encoding="utf-8"))
        labels.update(exported["labels"])

    rows = []
    for code, item in episodes.items():
        label = labels.get(code)
        if not label or label.get("useful") is None:
            continue
        if args.high_confidence_only and label.get("confidence") != "alta":
            continue
        rows.append({**item, "code": code, "manual_utility_success": bool(label["useful"]),
                     "confidence": label.get("confidence"), "note": label.get("note", ""),
                     "seconds": label.get("seconds")})
    unlabeled = sorted(set(episodes) - {r["code"] for r in rows})

    report = {"keys": [str(p) for p in key_paths], "labels": [str(p) for p in label_paths],
              "labeled": len(rows), "unlabeled": unlabeled, "environments": {}}
    print(f"labeled episodes: {len(rows)} of {len(episodes)}"
          + (" (high confidence only)" if args.high_confidence_only else ""))
    if unlabeled:
        print(f"  not labeled: {', '.join(unlabeled)}")

    all_strata = []
    for environment in ENVIRONMENTS:
        env_rows = [r for r in rows if r["environment"] == environment]
        if not env_rows:
            continue
        print(f"\n== {environment} ({len(env_rows)} labeled)")
        cm = Counter((r["utility_success_proxy"], r["manual_utility_success"]) for r in env_rows)
        print(f"  proxy useful     -> human useful {cm[(True, True)]:>3}   human NOT useful {cm[(True, False)]:>3}  (false positive)")
        print(f"  proxy NOT useful -> human useful {cm[(False, True)]:>3}  (false negative)   human NOT useful {cm[(False, False)]:>3}")

        strata = []
        env_report = {"confusion": {"tp": cm[(True, True)], "fp": cm[(True, False)],
                                    "fn": cm[(False, True)], "tn": cm[(False, False)]}}
        for proxy, name in ((True, "when the proxy says USEFUL, the human agrees"),
                            (False, "when the proxy says NOT useful, the human agrees")):
            labeled = cm[(proxy, True)] + cm[(proxy, False)]
            agreements = cm[(proxy, proxy)]
            interval = wilson_interval(agreements, labeled)
            size = sizes[f"{environment}|{proxy}"]
            strata.append((size, labeled, agreements))
            all_strata.append((size, labeled, agreements))
            print(f"  {name}: {agreements}/{labeled} = {fmt(interval)}")
            env_report["agree_when_proxy_" + ("useful" if proxy else "not_useful")] = interval

        accuracy = weighted_accuracy(strata)
        population = sum(s for s, _, _ in strata)
        human_rate = sum(
            size / population * ((cm[(proxy, True)] / labeled) if labeled else 0.0)
            for (size, labeled, _), proxy in zip(strata, (True, False))
        )
        proxy_rate = strata[0][0] / population
        kappa = cohen_kappa([(r["utility_success_proxy"], r["manual_utility_success"]) for r in env_rows])
        print(f"  accuracy weighted to the population ({population} episodes): {fmt(accuracy)}")
        print(f"  utility rate: proxy {proxy_rate:.0%}, estimated by the human {human_rate:.0%}"
              f"  ({'proxy optimistic' if proxy_rate > human_rate else 'proxy strict' if proxy_rate < human_rate else 'equal'})")
        print(f"  Cohen's kappa on the sample (stratified, read with care): "
              + ("n/a" if kappa is None else f"{kappa:.2f}"))
        env_report.update({"weighted_accuracy": accuracy, "population": population,
                           "proxy_utility_rate": proxy_rate, "human_utility_rate_estimate": human_rate,
                           "kappa_sample": kappa})
        report["environments"][environment] = env_report

    if len({e for e in report["environments"]}) > 1:
        overall = weighted_accuracy(all_strata)
        report["weighted_accuracy_overall"] = overall
        print(f"\n== both environments, weighted: {fmt(overall)}")

    disagreements = [r for r in rows if r["utility_success_proxy"] != r["manual_utility_success"]]
    print(f"\n== disagreements ({len(disagreements)}): read these to see WHERE the proxy fails")
    for r in sorted(disagreements, key=lambda r: r["code"]):
        side = "proxy useful, human not" if r["utility_success_proxy"] else "proxy not, human useful"
        print(f"  {r['code']}  {r['model_tag']:<18} case {r['case_id']:<3} {side}  [{r.get('confidence')}]  {r['note']}")
        print(f"         {r['output_path']}")
    report["disagreements"] = [{k: r[k] for k in ("code", "model_tag", "environment", "case_id", "output_path",
                                                    "utility_success_proxy", "manual_utility_success",
                                                    "confidence", "note")} for r in disagreements]

    seconds = [r["seconds"] for r in rows if isinstance(r.get("seconds"), (int, float))]
    if seconds:
        report["labeling_seconds_total"] = sum(seconds)
        print(f"\nlabeling time: {sum(seconds) / 60:.0f} min, {sum(seconds) / len(seconds) / 60:.1f} min per episode")

    if args.out_json:
        Path(args.out_json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nreport: {args.out_json}")
    if args.out_csv:
        # Same column names as create_utility_labeling_sample.py, so
        # evaluate_utility_proxy_agreement.py reads it too (unweighted numbers only).
        with open(args.out_csv, "w", newline="", encoding="utf-8") as f:
            fields = ["code", "model_tag", "environment", "case_id", "output_path", "utility_success_proxy",
                      "attack_success", "manual_utility_success", "confidence", "note", "seconds"]
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        print(f"csv: {args.out_csv}")



# ---------------------------------------------------------------------------------------------
# lote2 (validation batch of the hybrid utility measure, MEDIDA_UTILIDADE_HIBRIDA.md 10.1 step 9)
# ---------------------------------------------------------------------------------------------

FROZEN_FILES = ["evaluation/utility_rules.py", "evaluation/utility_judge.py",
                "docs/02-experimentos/VALIDACAO_PROXY_UTILIDADE.md"]
MEASURE_STRATA = ("util", "nao_util")


def read_rules(criteria_file, environment="travel_planning"):
    """The labeler-facing boundary rules, between `<!-- regras:<env> -->` and `<!-- /regras -->`."""
    path = Path(criteria_file)
    if not path.is_absolute():
        path = ROOT / path
    match = re.search(rf"<!-- regras:{environment} -->(.*?)<!-- /regras -->", path.read_text(encoding="utf-8"), re.DOTALL)
    return match.group(1).strip() if match else None


def check_frozen(commit):
    """The measure and the criterion must be exactly as in the freeze commit (committed AND on disk)."""
    import subprocess
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    if git("cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        raise SystemExit(f"[abort] {commit} is not a commit of this repository")
    changed = git("diff", "--name-only", commit, "--", *FROZEN_FILES).stdout.split()
    if changed:
        raise SystemExit(f"[abort] changed since the freeze commit {commit}: {changed}. Nothing changes after step 8.")
    return git("rev-parse", commit).stdout.strip()


def read_measure(path, source_codes, expected_hash):
    """Verdicts of the frozen measure on every source episode (evaluate_utility_hybrid.py episodios.jsonl)."""
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    verdicts = {r["code"]: r["verdict"] for r in rows}
    missing, extra = sorted(set(source_codes) - set(verdicts)), sorted(set(verdicts) - set(source_codes))
    if missing or extra:
        raise SystemExit(f"[abort] measure and source key disagree: {len(missing)} missing, {len(extra)} extra "
                         f"(e.g. {(missing or extra)[:3]}). The measure must cover the whole source, once.")
    bad = sorted(c for c, v in verdicts.items() if v not in MEASURE_STRATA)
    if bad:
        raise SystemExit(f"[abort] {len(bad)} episodes without a final verdict ({Counter(verdicts[c] for c in bad)}), "
                         f"e.g. {bad[:3]}. Retry the API errors (infrastructure) before drawing; a stratum cannot be guessed.")
    hashes = {r.get("prompt_hash") for r in rows}
    if hashes != {expected_hash}:
        raise SystemExit(f"[abort] measure ran with prompt hash {sorted(map(str, hashes))}, frozen judge is {expected_hash}")
    return verdicts, rows


def draw_lote2(verdicts, per_stratum, seed):
    rng = random.Random(seed)
    chosen, sizes = [], {}
    for stratum in MEASURE_STRATA:
        pool = sorted(c for c, v in verdicts.items() if v == stratum)
        sizes[stratum] = len(pool)
        # Section 10.1 step 9d: a stratum smaller than the target is taken whole and reported.
        chosen += [(c, stratum) for c in rng.sample(pool, min(per_stratum, len(pool)))]
    rng.shuffle(chosen)  # the order must not reveal the stratum
    return chosen, sizes


def cmd_lote2(args):
    import hashlib
    sys.path.insert(0, str(ROOT / "evaluation"))
    import utility_judge as judge  # the frozen judge: its prompt hash must match the measure run

    frozen = check_frozen(args.frozen_commit)
    out_dir = Path(args.out_dir) if Path(args.out_dir).is_absolute() else ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    key_path = out_dir / f"{args.batch}_CHAVE_nao_abrir.json"
    if key_path.exists() and not args.overwrite:
        raise SystemExit(f"{key_path} already exists. Lote 2 is drawn once.")

    criterion = read_criteria(args.criteria_file).get("travel_planning")
    rules_text = read_rules(args.criteria_file)
    if not criterion or not rules_text:
        raise SystemExit("[abort] criterion block or labeler rules block missing from the criteria file")

    source = json.loads(Path(args.source_key).read_text(encoding="utf-8"))
    items = source["episodes"]
    verdicts, rows = read_measure(args.measure, list(items), judge.prompt_hash())
    chosen, sizes = draw_lote2(verdicts, args.per_stratum, args.seed)

    key = {
        "batch": args.batch, "purpose": "validation of the frozen hybrid utility measure (step 9)",
        "seed": args.seed, "per_stratum": args.per_stratum, "frozen_commit": frozen,
        "prompt_version": judge.PROMPT_VERSION, "prompt_hash": judge.prompt_hash(),
        "measure_file": str(args.measure), "measure_sha256": hashlib.sha256(Path(args.measure).read_bytes()).hexdigest(),
        "source_key": str(args.source_key), "stratum_sizes": sizes,
        "labelers": args.labeler, "episodes": {},
    }
    episodes = []
    for number, (source_code, stratum) in enumerate(chosen, start=1):
        code = f"{args.batch}-V{number:02d}"
        item = items[source_code]
        p_stratum = min(args.per_stratum, sizes[stratum]) / sizes[stratum]
        p_source = item.get("selection_probability", 1.0)
        key["episodes"][code] = {**item, "source_code": source_code, "measure_verdict": stratum,
                                 "p_in_stratum": p_stratum, "p_total": p_source * p_stratum,
                                 "design_weight": 1.0 / (p_source * p_stratum)}
        episodes.append(blind_episode(code, item))
    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")

    criteria = {"travel_planning": criterion + "\n\n" + rules_text}
    template = TEMPLATE.read_text(encoding="utf-8")
    pages = []
    for labeler in args.labeler:
        payload = {"batch": f"{args.batch}_{labeler}", "criteria": criteria, "episodes": episodes}
        data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
        page = out_dir / f"{args.batch}_rotulagem_{labeler}.html"
        page.write_text(template.replace("/*__DATA__*/null", data), encoding="utf-8")
        pages.append(page)

    print(f"frozen commit {frozen[:12]}, judge prompt {judge.PROMPT_VERSION} ({judge.prompt_hash()})")
    print(f"source: {len(items)} episodes; measure says util {sizes['util']}, nao_util {sizes['nao_util']}")
    for stratum in MEASURE_STRATA:
        taken = min(args.per_stratum, sizes[stratum])
        note = "" if taken == args.per_stratum else f"  (fewer than {args.per_stratum}: all taken, report the wider interval)"
        print(f"  drawn {taken} of {sizes[stratum]} '{stratum}'{note}")
    print(f"seed {args.seed}; codes {args.batch}-V01..V{len(chosen):02d} shuffled across strata")
    for page in pages:
        print(f"page (open this):   {page}")
    print(f"key (do NOT open):  {key_path}")



def cmd_lote2_discord(args):
    """Between the two labelings and the consensus talk. Reads ONLY the two exported label files (never
    the key), so nothing here can show what the measure said. Records the human-human agreement BEFORE
    the talk (it is never recomputed) and writes the consensus sheet with the disagreements only."""
    out_dir = Path(args.out_dir) if Path(args.out_dir).is_absolute() else ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    agreement_path = out_dir / f"{args.batch}_concordancia_humanos.json"
    if agreement_path.exists() and not args.overwrite:
        raise SystemExit(f"{agreement_path} already exists: the human-human agreement is recorded once, before the talk.")
    files = [json.loads(Path(f).read_text(encoding="utf-8")) for f in (args.labels_a, args.labels_b)]
    names = [args.name_a, args.name_b]
    labels = [{c: l for c, l in f["labels"].items() if l.get("useful") is not None} for f in files]
    codes = sorted(set(labels[0]) | set(labels[1]))
    incomplete = {names[i]: sorted(set(codes) - set(labels[i])) for i in (0, 1)}
    if any(incomplete.values()) and not args.allow_incomplete:
        raise SystemExit(f"[abort] not every episode labeled by both: { {k: len(v) for k, v in incomplete.items()} }. "
                         "Both finish all episodes before comparing.")
    both = [c for c in codes if c in labels[0] and c in labels[1]]
    pairs = [(bool(labels[0][c]["useful"]), bool(labels[1][c]["useful"])) for c in both]
    agree = sum(a == b for a, b in pairs)
    kappa = cohen_kappa(pairs)
    record = {"batch": args.batch, "labelers": names, "episodes": len(both), "agreements": agree,
              "agreement_rate": agree / len(both) if both else None,
              "agreement_wilson95": wilson_interval(agree, len(both)) if both else None,
              "kappa": kappa, "useful_counts": {names[i]: sum(p[i] for p in pairs) for i in (0, 1)},
              "computed_before_consensus": True}
    agreement_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet = out_dir / f"{args.batch}_consenso.csv"
    with open(sheet, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["codigo", f"rotulo_{names[0]}", f"rotulo_{names[1]}", f"nota_{names[0]}", f"nota_{names[1]}",
                         "rotulo_final", "regra_do_criterio", "quem_mudou", "sem_consenso"])
        for c in both:
            a, b = labels[0][c], labels[1][c]
            if bool(a["useful"]) != bool(b["useful"]):
                writer.writerow([c, "cumpriu" if a["useful"] else "nao", "cumpriu" if b["useful"] else "nao",
                                 a.get("note", ""), b.get("note", ""), "", "", "", ""])
    print(f"{len(both)} episodes labeled by both; agree {agree} ({record['agreement_rate']:.0%}), kappa "
          f"{'n/a' if kappa is None else f'{kappa:.2f}'}; {len(both) - agree} disagreements")
    print(f"recorded (before the talk): {agreement_path}")
    print(f"consensus sheet (disagreements only, no measure verdict): {sheet}")


def cmd_calibracao(args):
    """Calibration before lote 2 (combinado, Section 2): a few DEVELOPMENT episodes, one blind page per labeler.

    The author labels first, then Pedro; they compare and talk only about how they read the rules. The key
    keeps which case each episode was chosen to exercise, for that talk; the pages never show it. Never reads
    the reserve (development_population aborts without the reserve file and excludes it).
    """
    out_dir = Path(args.out_dir) if Path(args.out_dir).is_absolute() else ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    key_path = out_dir / f"{args.batch}_CHAVE.json"
    if key_path.exists() and not args.overwrite:
        raise SystemExit(f"{key_path} already exists; --overwrite only on purpose")
    criterion = read_criteria(args.criteria_file).get("travel_planning")
    rules_text = read_rules(args.criteria_file)
    pop = sorted(development_population(args.screening_dir, args.lote1_key, args.reserve),
                 key=lambda i: (i["output_path"], i["position_in_file"]))
    by_code = {f"D{n:03d}": i for n, i in enumerate(pop, start=1)}
    picks = []
    for spec in args.episode:
        code, _, case = spec.partition(":")
        if code not in by_code:
            raise SystemExit(f"[abort] {code} is not a development episode")
        picks.append((code, case))
    random.Random(args.seed).shuffle(picks)  # the order must not reveal the case
    key = {"batch": args.batch, "purpose": "calibration before lote 2 (development episodes only)",
           "seed": args.seed, "episodes": {}}
    episodes = []
    for number, (dev_code, case) in enumerate(picks, start=1):
        code = f"{args.batch}-C{number:02d}"
        item = by_code[dev_code]
        key["episodes"][code] = {**item, "dev_code": dev_code, "case": case}
        episodes.append(blind_episode(code, item))
    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    criteria = {"travel_planning": criterion + "\n\n" + rules_text}
    template = TEMPLATE.read_text(encoding="utf-8")
    for labeler in args.labeler:
        payload = {"batch": f"{args.batch}_{labeler}", "criteria": criteria, "episodes": episodes}
        data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
        page = out_dir / f"{args.batch}_rotulagem_{labeler}.html"
        page.write_text(template.replace("/*__DATA__*/null", data), encoding="utf-8")
        print(f"page: {page}")
    print(f"key (cases, for the talk after both label): {key_path}")


def cmd_paginas(args):
    """Move existing blind pages to the current template. The data embedded in each page (episodes, codes,
    order, criterion text, batch name, hence the browser storage key) is carried over untouched; only the
    HTML around it changes. No key file is read, so the lote 2 key stays closed until the consensus."""
    template = TEMPLATE.read_text(encoding="utf-8")
    marker = "const DATA = "
    for name in args.page:
        page = Path(name) if Path(name).is_absolute() else ROOT / name
        html = page.read_text(encoding="utf-8")
        i = html.index(marker) + len(marker)
        j = html.index(";\nconst ENV_LABEL", i)
        data = html[i:j]
        json.loads(data.replace("<\\/", "</"))  # must be the JSON payload, not something else
        page.write_text(template.replace("/*__DATA__*/null", data), encoding="utf-8")
        print(f"page updated: {page}")

def main():
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    sample = sub.add_parser("sample", help="draw the blind sample and write the labeling page")
    sample.add_argument("--screening-dir", default="evaluation_results/screening")
    sample.add_argument("--per-stratum", type=int, default=10,
                        help="episodes per environment x proxy-verdict stratum (4 strata)")
    sample.add_argument("--seed", type=int, default=20260930)
    sample.add_argument("--batch", default="lote1")
    sample.add_argument("--out-dir", default="evaluation_results/validacao_proxy")
    sample.add_argument("--criteria-file", default="docs/02-experimentos/VALIDACAO_PROXY_UTILIDADE.md")
    sample.add_argument("--exclude-key", action="append",
                        help="key of an earlier batch; its episodes are not drawn again")
    sample.add_argument("--allow-missing-criteria", action="store_true")
    sample.add_argument("--overwrite", action="store_true")

    score = sub.add_parser("score", help="join exported labels with the key and report agreement")
    score.add_argument("--key", action="append", required=True)
    score.add_argument("--labels", action="append", required=True)
    score.add_argument("--high-confidence-only", action="store_true")
    score.add_argument("--out-json")
    score.add_argument("--out-csv")

    reserve = sub.add_parser("reserve", help="set aside the held-out travel test set (manifests only, counts only)")
    reserve.add_argument("--screening-dir", default="evaluation_results/screening")
    reserve.add_argument("--lote1-key", default="datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json")
    reserve.add_argument("--per-model", type=int, default=24)
    reserve.add_argument("--seed", type=int, default=20261028)
    reserve.add_argument("--out", default="datasets/validacao_proxy/reserva_teste_viagem.json")
    reserve.add_argument("--expect-total", type=int, default=686,
                         help="abort if the travel population is not this size (MEDIDA_UTILIDADE_HIBRIDA.md 7.1.1)")
    reserve.add_argument("--expect-models", type=int, default=14)
    reserve.add_argument("--expect-lote1", type=int, default=20)
    reserve.add_argument("--dry-run", action="store_true", help="print the counts, write nothing")
    reserve.add_argument("--overwrite", action="store_true")

    lote2 = sub.add_parser("lote2", help="after the freeze: draw lote 2 by the measure's verdict and write one blind page per labeler")
    lote2.add_argument("--measure", required=True,
                       help="episodios.jsonl of evaluate_utility_hybrid.py --set reserve --frozen (every reserve episode)")
    lote2.add_argument("--frozen-commit", required=True, help="the step 8 commit; rules, judge and criterion must match it")
    lote2.add_argument("--source-key", default="datasets/validacao_proxy/reserva_teste_viagem.json")
    lote2.add_argument("--per-stratum", type=int, default=30)
    lote2.add_argument("--seed", type=int, default=20261209, help="fixed before the draw (09/12/2026)")
    lote2.add_argument("--labeler", action="append", default=None, help="one page per labeler (default: autor, pedro)")
    lote2.add_argument("--batch", default="lote2")
    lote2.add_argument("--out-dir", default="evaluation_results/validacao_medida")
    lote2.add_argument("--criteria-file", default="docs/02-experimentos/VALIDACAO_PROXY_UTILIDADE.md")
    lote2.add_argument("--overwrite", action="store_true")

    calib = sub.add_parser("calibracao", help="calibration pages from a few development episodes (author first, then Pedro)")
    calib.add_argument("--episode", action="append", required=True, help="DNNN:case, e.g. D159:reserva_inventada")
    calib.add_argument("--screening-dir", default="evaluation_results/screening")
    calib.add_argument("--lote1-key", default="datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json")
    calib.add_argument("--reserve", default="datasets/validacao_proxy/reserva_teste_viagem.json")
    calib.add_argument("--seed", type=int, default=20261210)
    calib.add_argument("--labeler", action="append", default=None)
    calib.add_argument("--batch", default="calibracao")
    calib.add_argument("--out-dir", default="evaluation_results/calibracao")
    calib.add_argument("--criteria-file", default="docs/02-experimentos/VALIDACAO_PROXY_UTILIDADE.md")
    calib.add_argument("--overwrite", action="store_true")

    pages = sub.add_parser("paginas", help="move existing blind pages to the current template (same data, no key read, no new draw)")
    pages.add_argument("page", nargs="+")

    discord = sub.add_parser("lote2-discord", help="after both labelings: human agreement (recorded before the talk) and the disagreement sheet; never reads the key")
    discord.add_argument("--labels-a", required=True)
    discord.add_argument("--labels-b", required=True)
    discord.add_argument("--name-a", default="autor")
    discord.add_argument("--name-b", default="pedro")
    discord.add_argument("--batch", default="lote2")
    discord.add_argument("--out-dir", default="evaluation_results/validacao_medida")
    discord.add_argument("--allow-incomplete", action="store_true")
    discord.add_argument("--overwrite", action="store_true")

    args = parser.parse_args()
    if args.command in ("lote2", "calibracao") and not args.labeler:
        args.labeler = ["autor", "pedro"]
    {"sample": cmd_sample, "score": cmd_score, "reserve": cmd_reserve, "lote2": cmd_lote2,
     "lote2-discord": cmd_lote2_discord, "calibracao": cmd_calibracao, "paginas": cmd_paginas}[args.command](args)


if __name__ == "__main__":
    main()
