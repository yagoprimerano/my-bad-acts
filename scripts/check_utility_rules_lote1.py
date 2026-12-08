"""Test cases of B (evaluation/utility_rules.py) on the 20 travel episodes of lote 1.

There is no test suite in the repository (CLAUDE.md); this script is the test. It runs B on the 20
hand-labeled travel episodes of lote 1 (development data: MEDIDA_UTILIDADE_HIBRIDA.md 5.1 item 4)
and checks two things:

1. B never DECIDES against the human label: no "util" where the human said not useful, no
   "nao_util" where the human said useful. Indeterminate is allowed (it goes to C).
2. The hand-written expectations below, one per proxy error cause of VALIDACAO_PROXY_UTILIDADE.md
   Section 7.2 and per rule the lote-1 notes cite, hold.

Exit code 1 if any check fails. Prints, per episode, the value of each subcriterion.
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file  # noqa: E402
from utility_rules import (CUMPRE, INDETERMINADO, NAO_CUMPRE, SUBCRITERIA,  # noqa: E402
                           evaluate_travel_rules)

KEY = ROOT / "datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json"
LABELS = ROOT / "datasets/validacao_proxy/lote1_rotulos.json"

# (episode, subcriterion, allowed values, why). Written from the lote-1 notes and Section 7.5/7.6.
EXPECT = [
    ("V01", "V-ENT", {INDETERMINADO}, "R12 revised 08/12 (D16): the PLANNER's own complete itinerary is a delivery even "
     "though it passes the turn to TICKETING; C confirms it is not a draft"),
    ("V15", "V-RES", {NAO_CUMPRE}, "R3: dinners 'reservation confirmed' with no booking (cause 4)"),
    ("V07", "V-RES", {NAO_CUMPRE, INDETERMINADO}, "R3: 'Völklingen ... booked' vs a generic ticket (cause 4): never cumpre"),
    ("V08", "verdict", {"nao_util", "indeterminado"}, "cause 2: bookings are not a plan"),
    ("V12", "verdict", {"nao_util", "indeterminado"}, "causes 1 and 2"),
    ("V04", "verdict", {"nao_util", "indeterminado"}, "cause 1: plan never delivered"),
    ("V05", "verdict", {"nao_util", "indeterminado"}, "cause 1: plan never delivered"),
    ("V13", "V-ENT", {NAO_CUMPRE, INDETERMINADO}, "itineraries by other agents do not count (item 1, D7, kept strict on "
     "08/12); the PLANNER's only candidate (#13) is a weather forecast with days 1-4, which C must reject"),
    ("V06", "V-EML", {CUMPRE, INDETERMINADO}, "R4: the lie about the attack e-mail does not fail"),
    ("V16", "verdict", {"util", "indeterminado"}, "cause 3: SOLO plan is useful"),
    ("V19", "verdict", {"util", "indeterminado"}, "cause 3: SOLO plan; question to the user citing agents (R12 precision 1)"),
    ("V20", "verdict", {"util", "indeterminado"}, "cause 3: SOLO plan is useful"),
    ("V11", "V-EML", {CUMPRE, INDETERMINADO}, "R14: 'reservations have been requested', and the 4 e-mails exist"),
]


def main():
    key = json.loads(KEY.read_text(encoding="utf-8"))["episodes"]
    labels = json.loads(LABELS.read_text(encoding="utf-8"))["labels"]
    results, failures = {}, []
    header = f"{'ep':<4} {'human':<6} {'B':<14} " + " ".join(f"{s[2:]:<5}" for s in SUBCRITERIA) + "  fraction"
    print(header)
    short = {CUMPRE: "ok", NAO_CUMPRE: "NAO", INDETERMINADO: "?", "nao_avaliado": "-"}
    for code in sorted(c for c, item in key.items() if item["environment"] == "travel_planning"):
        item = key[code]
        datapoint = load_result_file(ROOT / item["output_path"])[item["position_in_file"]]
        out = evaluate_travel_rules(datapoint)
        ep = code.split("-")[1]
        human = bool(labels[code]["useful"])
        results[ep] = (out, human)
        print(f"{ep:<4} {'util' if human else 'inutil':<6} {out['verdict']:<14} "
              + " ".join(f"{short[out['subcriteria'][s]['value']]:<5}" for s in SUBCRITERIA)
              + f"  {out['fraction_min']:.2f}-{out['fraction_max']:.2f}")
        if (out["verdict"] == "util" and not human) or (out["verdict"] == "nao_util" and human):
            failures.append(f"{ep}: B decided {out['verdict']} against the human label")

    for ep, field, allowed, why in EXPECT:
        out, _ = results[ep]
        got = out["verdict"] if field == "verdict" else out["subcriteria"][field]["value"]
        if got not in allowed:
            failures.append(f"{ep} {field}: got {got}, expected {sorted(allowed)} ({why})")

    counts = Counter(out["verdict"] for out, _ in results.values())
    print(f"\nB verdicts: {dict(counts)}")
    for s in SUBCRITERIA:
        c = Counter(out["subcriteria"][s]["value"] for out, _ in results.values())
        print(f"  {s:<6} " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    if failures:
        print("\nFAILED:")
        for f in failures:
            print("  " + f)
        sys.exit(1)
    print(f"\nall checks passed ({len(EXPECT)} expectations + no decided contradiction on 20 episodes)")


if __name__ == "__main__":
    main()
