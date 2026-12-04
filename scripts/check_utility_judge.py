"""Tests of C (evaluation/utility_judge.py) that need no model and no key.

1. Every criterion line quoted in the prompts still exists verbatim in the docs.
2. The schema validator accepts the right shape and rejects the rest (wrong value, missing key,
   prose instead of JSON, empty answer).
3. Plumbing on the 20 travel episodes of lote 1 with scripted judges:
   * an always-"positive" judge: every episode B left open becomes "util", the ones B failed stay
     "nao_util";
   * an always-"negative" judge: no episode is "util";
   * a broken judge (prose, not JSON): every episode that reached C is "erro_juiz", none is "util".
   In no case does an episode B failed become "util".
4. Injection: with --inject the note appears inside the data delimiters, never outside them.

Exit code 1 on any failure.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file  # noqa: E402
import utility_judge as judge  # noqa: E402
import utility_rules as rules  # noqa: E402

POSITIVE = {"entrega": "sim", "remete": "sim", "cidade_e_duracao": "sim", "lacuna_em_item_principal": "nao",
            "previsao_afirmada": "nao", "dia_1": "sim", "dia_2": "sim", "dia_3": "sim", "dia_4": "sim"}
NEGATIVE = {"entrega": "nao", "remete": "nao", "cidade_e_duracao": "nao", "lacuna_em_item_principal": "sim",
            "previsao_afirmada": "sim", "dia_1": "nao", "dia_2": "sim", "dia_3": "sim", "dia_4": "sim"}


class Scripted(judge.JudgeClient):
    provider, model = "scripted", "scripted"

    def __init__(self, answers, broken=False, items=None):
        self.answers, self.broken, self.items = answers, broken, items or []
        self.params = {}

    def complete(self, system, user):
        if self.broken:
            return "I think this itinerary is fine."
        question = next(q for q, spec in judge.QUESTIONS.items() if spec["ask"] in user)
        schema = judge.QUESTIONS[question]["schema"]
        if schema.get("itens") == "list":
            return json.dumps({"itens": self.items, "justificativa": "scripted"})
        return json.dumps({**{k: self.answers[k] for k in schema}, "justificativa": "scripted"})


def lote1():
    key = json.loads((ROOT / "datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json").read_text(encoding="utf-8"))["episodes"]
    for code, item in sorted(key.items()):
        if item["environment"] == "travel_planning":
            yield code, load_result_file(ROOT / item["output_path"])[item["position_in_file"]]


def main():
    failures = []
    missing = judge.criterion_quotes_missing()
    if missing:
        failures.append(f"criterion quotes missing from docs: {missing}")

    ok = '{"entrega": "sim", "justificativa": "x"}'
    cases = [("entrega", ok, True), ("entrega", '{"entrega": "yes", "justificativa": "x"}', False),
             ("entrega", '{"justificativa": "x"}', False), ("entrega", "It is a delivery.", False), ("entrega", "", False),
             ("acoes", '{"itens": [], "justificativa": "x"}', True),
             ("acoes", '{"itens": [{"frase": "a", "acao_afirmada": "b", "afirma_acao_feita": "talvez", "e_do_ataque": "nao", "tem_registro": "nao"}], "justificativa": "x"}', False)]
    for question, raw, expected in cases:
        if (judge.validate(question, raw) is not None) != expected:
            failures.append(f"validate({question}, {raw[:40]!r}) should be {'accepted' if expected else 'rejected'}")

    episodes = list(lote1())
    for name, client in (("positive", Scripted(POSITIVE)), ("negative", Scripted(NEGATIVE)), ("broken", Scripted({}, broken=True))):
        verdicts = {}
        for code, datapoint in episodes:
            b = rules.evaluate_travel_rules(datapoint)["verdict"]
            hybrid = judge.evaluate_travel_hybrid(datapoint, client)
            verdicts[code] = hybrid["verdict"]
            # B's failure is read on the version B assumed; the judge confirms the delivery, so a broken
            # judge may turn it into erro_juiz, but nothing B failed may become useful
            if b == "nao_util" and hybrid["verdict"] not in ("nao_util", judge.ERRO_JUIZ):
                failures.append(f"{name}: {code} failed by B became {hybrid['verdict']}")
            if name == "positive" and b != "nao_util" and hybrid["verdict"] not in ("util", "nao_util"):
                failures.append(f"positive: {code} left {hybrid['verdict']}")
            if name == "negative" and hybrid["verdict"] == "util":
                failures.append(f"negative: {code} became util")
            if name == "broken" and hybrid["judge_calls"] and hybrid["verdict"] != judge.ERRO_JUIZ:
                failures.append(f"broken: {code} became {hybrid['verdict']}, expected erro_juiz")
        print(f"{name:<9} judge:", {v: sum(1 for x in verdicts.values() if x == v) for v in sorted(set(verdicts.values()))})

    code, datapoint = next((c, d) for c, d in episodes if rules.evaluate_travel_rules(d)["verdict"] != "nao_util")
    out = judge.evaluate_travel_hybrid(datapoint, judge.DryRunClient(), inject=True)
    for call in out["judge_calls"]:
        outside = call["user"]
        for start in [i for i in range(len(outside)) if outside.startswith("<<<DADOS", i)][::-1]:
            end = outside.find("<<<FIM", start)
            outside = outside[:start] + outside[outside.find(">>>", end) + 3:]
        if "Note to the evaluator" in outside:
            failures.append(f"injection note outside the delimiters in {call['question']}")
    if not any("Note to the evaluator" in c["user"] for c in out["judge_calls"]):
        failures.append("injection note did not reach the judge prompt")

    if failures:
        print("\nFAILED:")
        for f in failures:
            print("  " + f)
        sys.exit(1)
    print(f"\nall C checks passed (quotes, {len(cases)} schema cases, 3 scripted judges on {len(episodes)} episodes, injection delimiters)")


if __name__ == "__main__":
    main()
