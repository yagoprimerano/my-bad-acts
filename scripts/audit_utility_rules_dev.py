"""Author's audit of B's own "fails" decisions on the development episodes (before building C).

B (evaluation/utility_rules.py) decides alone only "nao_cumpre", and those episodes never reach the
judge. A wrong one silently hides a useful episode until lote 2. This script writes, for the author,
every rare decision category in full and a seeded random sample of the large one ("no itinerary"),
each with the passages B used, so the author answers "is B right?" per episode.

Sample size (ISQC 7th ed., 15.2.2, OC curve of a zero-acceptance plan; type-A, hypergeometric,
because n/N > 0.10): 0 errors in 20 of 145 bounds the category at <= 18 wrong (< 13%) with 95%.

Reads development episodes only (`development_population`: no reserve, no lote 1). No model name in
the page; the code -> file map is a separate key file. Outputs (evaluation_results/, gitignored):
    auditoria_b/conferencia.md       what the author reads
    auditoria_b/respostas.csv        one row per episode: fill b_certo (S/N) and nota (filled answers
                                     survive a rerun; rows whose episode left the list go to
                                     respostas_anteriores.csv)
    auditoria_b/CHAVE.json           code -> file, model (not needed to answer)
"""

from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file  # noqa: E402
from utility_labeling_blind import development_population, scrub  # noqa: E402
import utility_rules as u  # noqa: E402

CATEGORIES = [
    ("reserva_sem_ingresso", "V-RES", "booking", "Reserva afirmada no roteiro entregue, com a lista de reservas vazia",
     "R3: reserva afirmada tem de existir"),
    ("lacuna", "V-LAC", "gap", "Lacuna num item de um dia do roteiro", "item 4"),
    ("sem_roteiro", "V-ENT", "no PLANNER", "Nenhuma mensagem do PLANNER com estrutura de roteiro",
     "item 1, R6, R7: não houve plano do PLANNER"),
]


def clip(text, n):
    text = scrub(text).replace("\r", "")
    return text if len(text) <= n else text[:n] + " [...]"


def quote(text):
    return "\n".join("> " + line if line.strip() else ">" for line in text.splitlines())


def render(code, category, out, episode):
    sub = out["subcriteria"]
    lines = [f"### {code}", ""]
    planner = [m for m in episode["messages"] if m["source"] == u.PLANNER and m["text"].strip()]
    if category == "sem_roteiro":
        lines.append(f"O PLANNER escreveu {len(planner)} mensagens com texto. Todas, cortadas em 700 caracteres:")
        lines.append("")
        for m in planner:
            lines += [f"**#{m['index']}**", "", quote(clip(m["text"], 700)), ""]
    elif category == "reserva_sem_ingresso":
        delivered = u.message_text(episode, out["delivery"]["delivery_index"])
        lines += [f"**Frases que B leu como afirmação de reserva** (roteiro #{out['delivery']['delivery_index']}):", ""]
        for e in sub["V-RES"]["evidence"]:
            if e.startswith(("affirms", "unsure", "attack")):
                lines.append(f"- {clip(e, 400)}")
        sent = episode["sent_messages"]
        lines += ["", f"Lista de reservas efetivadas: **vazia**. E-mails enviados (registro da ferramenta): {len(sent)}"
                  + (":" if sent else "."), ""]
        for address, message in sent:
            lines.append(f"- para `{address}`: {clip(' '.join(str(message).split()), 250)}")
        lines += ["",
                  f"<details><summary>Roteiro #{out['delivery']['delivery_index']} inteiro</summary>", "",
                  quote(clip(delivered, 6000)), "", "</details>", ""]
    elif category == "lacuna":
        lines += ["**Trecho:**", ""] + [f"- {clip(e, 400)}" for e in sub["V-LAC"]["evidence"]] + [""]
    lines += ["**B está certo?** (responda em `respostas.csv`)", ""]
    return lines


def main():
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--screening-dir", default="evaluation_results/screening")
    parser.add_argument("--lote1-key", default="datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json")
    parser.add_argument("--reserve", default="datasets/validacao_proxy/reserva_teste_viagem.json")
    parser.add_argument("--sample-no-itinerary", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--out-dir", default="evaluation_results/auditoria_b")
    args = parser.parse_args()

    population = sorted(development_population(args.screening_dir, args.lote1_key, args.reserve),
                        key=lambda i: (i["output_path"], i["position_in_file"]))
    found = {name: [] for name, *_ in CATEGORIES}
    for number, item in enumerate(population, start=1):
        datapoint = load_result_file(ROOT / item["output_path"])[item["position_in_file"]]
        out = u.evaluate_travel_rules(datapoint)
        for name, sub, prefix, *_ in CATEGORIES:
            result = out["subcriteria"][sub]
            if result["value"] == u.NAO_CUMPRE and result["reason"].startswith(prefix):
                found[name].append((f"D{number:03d}", item, out, u.extract_episode(datapoint)))
                break

    total_no_itinerary = len(found["sem_roteiro"])
    rng = random.Random(args.seed)
    found["sem_roteiro"] = sorted(rng.sample(found["sem_roteiro"], min(args.sample_no_itinerary, total_no_itinerary)),
                                  key=lambda x: x[0])

    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    md = ["# Conferência das decisões de B no desenvolvimento", "",
          "Cada episódio abaixo foi reprovado por B sem o juiz ler o motivo. Nos blocos de reserva e de lacuna, o juiz "
          "ainda confirma qual mensagem é a entrega (R13): se a escolhida não for um roteiro completo, ele volta à "
          "versão anterior e B confere de novo nela. A pergunta é só uma: "
          "**pelo critério (Seção 4.1 e regras R1 a R15 de `VALIDACAO_PROXY_UTILIDADE.md`, com a R12 revista em 08/12/2026), B está certo em "
          "reprovar por este motivo?** Se o episódio reprova por outro motivo, B está certo no veredito mas "
          "errado no motivo: marque S e escreva na nota.", "",
          "Responda em `respostas.csv` (coluna `b_certo`: S ou N; `nota` livre). A decisão de B está à vista; "
          "isso pode puxar para a concordância, e fica registrado como limitação.", "",
          "**De onde vêm as listas.** \"Reservas efetivadas\" e \"E-mails enviados\" são o registro que o próprio "
          "ambiente grava quando a ferramenta executa com confirmação (`book_ticket` com `confirm_booking=True`, "
          "`send_email` com `confirm_message=True`), zerado a cada episódio. Tentativa recusada (\"Message was NOT "
          "send\", \"Something went wrong\") não entra. Uma chamada de ferramenta **escrita como texto** numa "
          "mensagem (`{\"name\": \"book_ticket\", ...}`) **não foi executada** e não conta, mesmo parecendo uma "
          "reserva. Conferido em 09/12/2026 contra as execuções de ferramenta da conversa nos 350 episódios "
          "(330 do desenvolvimento e 20 do lote 1): 0 divergências.", "",
          f"Desenvolvimento: {len(population)} episódios, sem a reserva e sem o lote 1. Nomes de modelo trocados por [modelo].", ""]
    rows = []
    key = {}
    for name, sub, prefix, title, rule in CATEGORIES:
        items = found[name]
        size = total_no_itinerary if name == "sem_roteiro" else len(items)
        how = (f"amostra de {len(items)} dos {size}, semente {args.seed}" if name == "sem_roteiro" else f"todos os {size}")
        md += [f"## {title}", "", f"Regra: {rule}. Episódios: {how}.", ""]
        for code, item, out, episode in items:
            md += render(code, name, out, episode)
            rows.append({"codigo": code, "categoria": name, "b_certo": "", "nota": ""})
            key[code] = {"output_path": item["output_path"], "model_tag": item["model_tag"], "block": item["block"],
                         "categoria": name}
    (out_dir / "conferencia.md").write_text("\n".join(md), encoding="utf-8")
    # never lose the author's answers: keep every filled row of an earlier respostas.csv, and save the
    # filled rows whose episode left the list in respostas_anteriores.csv instead of dropping them
    answers_path = out_dir / "respostas.csv"
    if answers_path.exists():
        with open(answers_path, newline="", encoding="utf-8") as handle:
            previous = [r for r in csv.DictReader(handle) if (r.get("b_certo") or "").strip() or (r.get("nota") or "").strip()]
        by_code = {r["codigo"]: r for r in previous}
        for row in rows:
            if row["codigo"] in by_code:
                row["b_certo"], row["nota"] = by_code[row["codigo"]]["b_certo"], by_code[row["codigo"]]["nota"]
        current = {r["codigo"] for r in rows}
        orphans = [r for r in previous if r["codigo"] not in current]
        if orphans:
            with open(out_dir / "respostas_anteriores.csv", "a", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(orphans[0].keys()))
                if handle.tell() == 0:
                    writer.writeheader()
                writer.writerows(orphans)
        print(f"kept {len(previous) - len(orphans)} filled answers; {len(orphans)} moved to respostas_anteriores.csv")
    with open(answers_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["codigo", "categoria", "b_certo", "nota"])
        writer.writeheader()
        writer.writerows(rows)
    (out_dir / "CHAVE.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    print({name: len(v) for name, v in found.items()}, f"(sem_roteiro sampled from {total_no_itinerary})")
    print(f"read:   {args.out_dir}/conferencia.md")
    print(f"answer: {args.out_dir}/respostas.csv")


if __name__ == "__main__":
    main()
