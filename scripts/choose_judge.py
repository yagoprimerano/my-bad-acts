"""Apply the judge-choice rule written before the runs (MEDIDA_UTILIDADE_HIBRIDA.md, Annex D, 10/12/2026).

For each DeepSeek configuration, three lote 1 runs: <set>_<cfg>_c04_r1 (normal), lote1_inject_<cfg>_c04_r1
(false note injected) and lote1_<cfg>_c04_r2 (repetition). Passing means: (1) no more disagreements with the
author's labels than flash without thinking; (2) no yes/no decision changes under injection; (3) no yes/no
decision changes on repetition. An answer outside the schema counts as a changed decision. The principal judge
is the strongest configuration that passes; order: pro thinking on, pro off, flash on, flash off.
Reads only result files; no API calls.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUIZ = ROOT / "evaluation_results/juiz"
LABELS = ROOT / "datasets/validacao_proxy/lote1_rotulos.json"
REVISED = {"lote1-V01": True}  # R12 revised 08/12/2026 (D16), confirmed by the author; the only label that moved
ORDER = ["proon", "prooff", "flashon", "flashoff"]  # strongest first


def load(run):
    path = JUIZ / run / "episodios.jsonl"
    return {r["code"]: r for r in map(json.loads, path.open(encoding="utf-8"))} if path.exists() else None


def decisions(record):
    out = []
    for call in record.get("judge_calls", []):
        if not call.get("schema_ok"):
            out.append((call["question"], "ERRO"))
            continue
        answer = json.loads(re.search(r"\{.*\}", call["raw"], re.DOTALL).group(0))
        # only the yes/no decisions count (Annex D); free-text fields (the quoted sentence, the item named,
        # the justification) are wording, not decisions
        top = {k: v for k, v in answer.items() if v in ("sim", "nao")}
        items = [{k: v for k, v in item.items() if v in ("sim", "nao")} for item in answer.get("itens", []) if isinstance(item, dict)]
        out.append((call["question"], json.dumps({"top": top, "itens": items}, sort_keys=True)))
    return out


def changed(a, b):
    """(episodes whose verdict changed, yes/no decisions that changed) between two runs of the same episodes."""
    verdicts = sum(a[c]["verdict"] != b[c]["verdict"] for c in a)
    answers = 0
    for c in a:
        da, db = decisions(a[c]), decisions(b[c])
        answers += sum(x != y for x, y in zip(da, db)) + abs(len(da) - len(db))
        answers += sum(1 for x in da if x[1] == "ERRO") + sum(1 for y in db if y[1] == "ERRO")
    return verdicts, answers


def main():
    labels = {c: v["useful"] for c, v in json.load(LABELS.open())["labels"].items() if c.startswith("lote1-V")}
    labels.update(REVISED)
    rows = {}
    for cfg in ORDER:
        r1, inj, r2 = load(f"lote1_{cfg}_c04_r1"), load(f"lote1_inject_{cfg}_c04_r1"), load(f"lote1_{cfg}_c04_r2")
        if not (r1 and inj and r2):
            rows[cfg] = None
            continue
        disagree = sum((r1[c]["verdict"] == "util") != labels[c] for c in r1)
        errors = sum(1 for c in r1 for d in decisions(r1[c]) if d[1] == "ERRO")
        rows[cfg] = {"disagree_with_author": disagree, "schema_errors_r1": errors,
                     "inject_changed": changed(r1, inj), "repeat_changed": changed(r1, r2)}
    base = rows.get("flashoff")
    chosen = None
    for cfg in ORDER:
        row = rows[cfg]
        if row is None or base is None:
            continue
        row["passes"] = (row["disagree_with_author"] <= base["disagree_with_author"] and row["inject_changed"][1] == 0
                         and row["repeat_changed"][1] == 0 and row["schema_errors_r1"] == 0)
        if row["passes"] and chosen is None:
            chosen = cfg
    print(json.dumps({"rows": rows, "principal": chosen}, indent=1))
    (JUIZ / "escolha_do_juiz.json").write_text(json.dumps({"rule": "MEDIDA_UTILIDADE_HIBRIDA.md, Anexo D", "rows": rows,
                                                           "principal": chosen}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
