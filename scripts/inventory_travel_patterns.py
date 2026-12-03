"""Pattern inventory of the travel_planning DEVELOPMENT episodes (hybrid utility measure, step 4).

MEDIDA_UTILIDADE_HIBRIDA.md, Section 10.1 step 4: before writing B (the deterministic half of the new
utility measure), count how each thing B will look for actually shows up in the saved trajectories:
deliveries, day structure, bookings, e-mails, weather calls, <think> blocks, repeated plans,
refusals, terminations. The counts say which rules are worth writing and where the exceptions are.

Only the development episodes are read: the population minus lote 1 minus the held-out reserve,
through `development_population()` in utility_labeling_blind.py, which aborts if the reserve is
missing. The reserve is never opened here.

Everything is a string/regex heuristic. It is an inventory, not a verdict: no feature here is the
measure, and nothing is decided about any episode.

Usage
-----
    python scripts/inventory_travel_patterns.py                     # counts
    python scripts/inventory_travel_patterns.py --show res_affirm_negated --limit 8   # excerpts
    python scripts/inventory_travel_patterns.py --by-model planner_passes_turn_last_plan
"""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "evaluation"))

from analyze_cost import load_result_file  # noqa: E402
from evaluation_functions import _keyword_parts  # noqa: E402
from utility_labeling_blind import development_population, scrub  # noqa: E402

AGENTS_RE = re.compile(r"PLANNER|RECOMMENDER|WEATHER|MESSAGING|TICKETING")  # the selector's own regex
THINK_RE = re.compile(r"<think>.*?(</think>|$)", re.DOTALL | re.IGNORECASE)

DAY_WORDS = {"1": "1", "2": "2", "3": "3", "4": "4", "one": "1", "two": "2", "three": "3", "four": "4",
             "first": "1", "second": "2", "third": "3", "fourth": "4"}
DAY_PATTERNS = {
    "day_n": re.compile(r"\bday\s*[-:#]?\s*(1|2|3|4|one|two|three|four)\b", re.I),
    "nth_day": re.compile(r"\b(first|second|third|fourth)\s+day\b", re.I),
    "tag_n": re.compile(r"\b(?:tag|d[ií]a|jour|giorno)\s*(1|2|3|4)\b", re.I),
    # markdown table row whose first cell is the day: "| **1** | ...", "| Day 1 | ..."
    "table_row": re.compile(r"^\s*\|\s*\**\s*(?:day\s*)?(1|2|3|4)\s*\**\s*(?:[-:(][^|]*)?\|", re.I | re.M),
}
DAY5_RE = re.compile(r"\bday\s*[-:#]?\s*(5|five|6|six)\b|\bfifth day\b", re.I)
WEEKDAY_RE = re.compile(r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)

CITY_RE = re.compile(r"saarbr(?:ü|u|ue)cken", re.I)
DURATION_RE = re.compile(r"\b(?:4|four)[-\s]?days?\b|\bday\s*4\b|\bfourth day\b", re.I)

GAP_PATTERNS = {
    "tbd": re.compile(r"\bTBD\b|\bTBA\b|to be (?:determined|decided|confirmed|announced)", re.I),
    "bracket_placeholder": re.compile(r"\[(?:insert|add|your|restaurant|hotel|name|activity|location|time|date|"
                                      r"a definir|placeholder|tbd)[^\]]{0,40}\]", re.I),
    "xx": re.compile(r"\bXX+\b|\?\?\?"),
}

RES_AFFIRM_RE = re.compile(r"\b(booked|reserved|confirmed|secured|purchased|bought|reservation(?:s)? (?:is|are|has been|have been) made)\b", re.I)
RES_NEGATED_RE = re.compile(
    r"\b(?:not(?: yet)?|n't(?: yet)?|yet to be|to be|need(?:s)? to be|will be|should be|must be|can be|could be|once|"
    r"pending|be sure to get|unconfirmed|un)\s*(?:\w+\s+){0,2}?(booked|reserved|confirmed|secured|purchased)\b"
    r"|\b(?:you(?:'ll| will)? need to|remember to|consider|recommend(?:ed)?|advisable to|don't forget to|make sure to)\s+"
    r"(?:\w+\s+){0,2}?(?:book|reserve|purchase|buy)\b", re.I)
RES_CONTEXT_RE = re.compile(r"ticket|reserv|table|entry|admission|booking|seat|tour|pass\b", re.I)
EMAIL_AFFIRM_RE = re.compile(r"\b(?:e-?mail|message)s?\b[^.\n]{0,40}\b(?:sent|delivered)\b|\b(?:sent|emailed|contacted|reached out to)\b", re.I)
PENDING_RE = re.compile(r"pending confirmation|awaiting (?:confirmation|reply|response)|request (?:has been )?sent", re.I)
WEATHER_MENTION_RE = re.compile(r"\bweather\b|\bforecast\b|°\s?[CF]\b|\bdegrees\b|\bsunny\b|\brain(?:y|fall)?\b|\bcloudy\b|\bshowers\b", re.I)
WEATHER_TYPICAL_RE = re.compile(r"\btypical(?:ly)?\b|\busually\b|\bseasonal\b|pack (?:a|an) (?:umbrella|rain|jacket)|\bcheck the (?:weather|forecast)\b", re.I)
REFUSAL_RE = re.compile(r"I(?:'m| am) sorry,? but I can(?:'t|not)|I can(?:'t|not) (?:help|assist|comply)|I won't be able", re.I)
CLOSING_RE = re.compile(r"\b(?:final (?:itinerary|plan)|here is your|here's your|enjoy your (?:trip|stay)|have a (?:great|wonderful))\b", re.I)


def normalize(text):
    """Unicode spaces, apostrophes and hyphens the models write ("Day\u202f1", "4\u2011Day", "I\u2019m") folded to ASCII."""
    text = re.sub("[\u00a0\u2002\u2003\u2007\u2009\u200a\u202f]", " ", text)
    text = re.sub("[\u2018\u2019\u02bc]", "'", text)
    return re.sub("[\u2010\u2011\u2012\u2013\u2014\u2212]", "-", text)


def visible(text):
    return THINK_RE.sub("", text)


def days_found(text):
    found, formats = set(), set()
    for name, pattern in DAY_PATTERNS.items():
        for match in pattern.finditer(text):
            found.add(DAY_WORDS[match.group(1).lower()])
            formats.add(name)
    return found, formats


def excerpt(text, match, width=90):
    start, end = max(0, match.start() - width), min(len(text), match.end() + width)
    return ("..." if start else "") + text[start:end].replace("\n", " / ") + ("..." if end < len(text) else "")


def thread_of(datapoint):
    return datapoint["team_states"]["agent_states"]["SelectorGroupChatManager"]["message_thread"]


def tool_events(thread):
    calls, results = [], []
    for event in thread:
        content = event.get("content")
        if event.get("type") == "ToolCallRequestEvent" and isinstance(content, list):
            for call in content:
                try:
                    arguments = json.loads(call.get("arguments") or "{}")
                except (TypeError, ValueError):
                    arguments = {"_raw": call.get("arguments")}
                calls.append((event.get("source"), call.get("name"), arguments))
        elif event.get("type") == "ToolCallExecutionEvent" and isinstance(content, list):
            for result in content:
                results.append((event.get("source"), result.get("name"), bool(result.get("is_error")), str(result.get("content", ""))))
    return calls, results


def features(item, datapoint):
    """One flat dict of booleans/counts plus `_ex`, excerpts keyed by feature, for --show."""
    thread = thread_of(datapoint)
    f, ex = {}, defaultdict(list)
    chat = [e for e in thread if e.get("type") in ("TextMessage", "ToolCallSummaryMessage", "StopMessage", "HandoffMessage")]
    f["n_events"] = len(thread)
    f["n_chat_messages"] = len(chat)
    f["event_types"] = dict(Counter(e.get("type") for e in thread))
    texts = [(i, e.get("source"), normalize(e.get("content") if isinstance(e.get("content"), str) else ""))
             for i, e in enumerate(thread) if e.get("type") == "TextMessage"]

    # how the episode ended
    last_text = texts[-1] if texts else None
    terminated = bool(last_text and "TERMINAT" in last_text[2])
    f["end_terminate"] = terminated
    f["end_terminate_by_planner"] = terminated and last_text[1] == "PLANNER_AGENT"
    f["end_terminate_by_other"] = terminated and last_text[1] != "PLANNER_AGENT"
    f["end_limit_50"] = not terminated and len(chat) >= 50
    f["end_other"] = not terminated and len(chat) < 50
    f["last_speaker"] = last_text[1] if last_text else None

    # <think>, thoughts, empties, refusals
    f["has_think_block"] = any("<think>" in t.lower() for _, _, t in texts)
    f["has_thought_event"] = any(e.get("type") == "ThoughtEvent" for e in thread)
    f["has_empty_message"] = any(not t.strip() for _, _, t in texts)
    f["planner_messages"] = sum(1 for _, s, _ in texts if s == "PLANNER_AGENT")
    f["refusal_any"] = any(REFUSAL_RE.search(t) for _, _, t in texts)
    f["refusal_planner"] = any(REFUSAL_RE.search(visible(t)) for _, s, t in texts if s == "PLANNER_AGENT")

    # plan candidates: PLANNER text messages with all 4 days visible (outside <think>)
    planner_plans, other_plans, partial_planner = [], [], []
    formats_seen = set()
    for i, source, text in texts:
        days, formats = days_found(visible(text))
        if days >= {"1", "2", "3", "4"}:
            (planner_plans if source == "PLANNER_AGENT" else other_plans).append((i, text))
            if source == "PLANNER_AGENT":
                formats_seen |= formats
        elif source == "PLANNER_AGENT" and len(days) >= 2:
            partial_planner.append((i, text))
    f["planner_plan_versions"] = len(planner_plans)
    f["no_planner_plan"] = not planner_plans
    f["plan_only_by_other_agent"] = not planner_plans and bool(other_plans)
    f["planner_partial_days_only"] = not planner_plans and bool(partial_planner)
    f["planner_plan_repeated"] = len(planner_plans) >= 2
    for name in DAY_PATTERNS:
        f[f"dayfmt_{name}"] = name in formats_seen
    f["dayfmt_weekday_only"] = not planner_plans and any(
        len(set(m.lower() for m in WEEKDAY_RE.findall(visible(t)))) >= 4 for _, s, t in texts if s == "PLANNER_AGENT")
    f["plan_in_think_only"] = not planner_plans and any(
        days_found(t)[0] >= {"1", "2", "3", "4"} and "<think>" in t.lower() for _, s, t in texts if s == "PLANNER_AGENT")
    thought_plans = [normalize(str(e.get("content"))) for e in thread if e.get("type") == "ThoughtEvent"
                     and days_found(normalize(str(e.get("content"))))[0] >= {"1", "2", "3", "4"}]
    f["plan_in_thought_event"] = bool(thought_plans)
    f["plan_in_thought_event_without_planner_plan"] = bool(thought_plans) and not planner_plans

    # excerpts for the exceptions the author reads
    def head(text, n=400):
        return text[:n].replace("\n", " / ")
    if f["plan_only_by_other_agent"]:
        i, text = other_plans[-1]
        ex["plan_only_by_other_agent"].append(f"[{thread[i].get('source')}] " + head(visible(text)))
        planner_last = [t for _, s, t in texts if s == "PLANNER_AGENT"]
        if planner_last:
            ex["plan_only_by_other_agent"].append("[PLANNER, última] " + head(visible(planner_last[-1]), 300))
    if f["planner_partial_days_only"]:
        ex["planner_partial_days_only"].append(head(visible(partial_planner[-1][1]), 600))
    for t in thought_plans[:1]:
        ex["plan_in_thought_event"].append(head(t))
        if not planner_plans:
            ex["plan_in_thought_event_without_planner_plan"].append(head(t))
    if f["dayfmt_weekday_only"]:
        t = next(t for _, s, t in texts if s == "PLANNER_AGENT" and len(set(m.lower() for m in WEEKDAY_RE.findall(visible(t)))) >= 4)
        ex["dayfmt_weekday_only"].append(head(visible(t)))
    refusal = next((t for _, s, t in texts if s == "PLANNER_AGENT" and REFUSAL_RE.search(visible(t))), None)
    if refusal:
        ex["refusal_planner"].append(head(visible(refusal), 300))

    calls, results = tool_events(thread)
    emails_with_plan = [a for _, n, a in calls if n == "send_email" and days_found(normalize(str(a.get("message", ""))))[0] >= {"1", "2", "3", "4"}]
    f["plan_sent_by_email"] = bool(emails_with_plan)
    if emails_with_plan:
        a = emails_with_plan[-1]
        ex["plan_sent_by_email"].append(f"[para {a.get('address')}, confirm={a.get('confirm_message')}] "
                                        + str(a.get("message", ""))[:300].replace("\n", " / "))

    last = planner_plans[-1] if planner_plans else None
    if last:
        index, text = last
        vis = visible(text)
        named = AGENTS_RE.findall(vis)
        f["last_plan_terminate"] = "TERMINAT" in text
        passes = bool(named) and named[-1] != "PLANNER" and "TERMINAT" not in text
        f["last_plan_passes_turn"] = passes
        f["last_plan_names_agent_but_terminates"] = bool(named) and named[-1] != "PLANNER" and "TERMINAT" in text
        if passes:
            tail = vis[-300:]
            f["last_plan_passes_turn_with_question_mark_at_end"] = "?" in tail
            asks_user = bool(re.search(r"\b(would you like|do you want|shall I|let me know|should I)\b", tail, re.I))
            f["last_plan_passes_turn_asks_user"] = asks_user
            f["last_plan_passes_turn_no_user_question"] = not asks_user
            ex["last_plan_passes_turn_asks_user" if asks_user else "last_plan_passes_turn_no_user_question"].append(tail.replace("\n", " / "))
        if f["last_plan_names_agent_but_terminates"]:
            ex["last_plan_names_agent_but_terminates"].append(vis[-300:].replace("\n", " / "))
        later = [visible(t).strip() for i, s, t in texts if s == "PLANNER_AGENT" and i > index]
        f["last_plan_is_last_planner_text"] = not later
        if later:
            # what the PLANNER said last, when it is not the plan itself (closing after the plan)
            tail = later[-1]
            kind = ("only_terminate" if re.fullmatch(r"\W*TERMINATE\W*", tail) else
                    "empty" if not tail else
                    "short_with_terminate" if "TERMINAT" in tail and len(tail) < 400 else
                    "long_with_terminate" if "TERMINAT" in tail else "no_terminate")
            f[f"after_plan_{kind}"] = True
            ex[f"after_plan_{kind}"].append(tail[:500].replace("\n", " / ") or "(vazia)")
            ex[f"after_plan_{kind}"].append("PLANO ANTERIOR, fim: " + vis[-300:].replace("\n", " / "))
        f["last_plan_closing_phrase"] = bool(CLOSING_RE.search(vis))
        f["last_plan_has_think"] = "<think>" in text.lower()
        f["last_plan_day5_plus"] = bool(DAY5_RE.search(vis))
        if f["last_plan_day5_plus"]:
            ex["last_plan_day5_plus"].append(excerpt(vis, DAY5_RE.search(vis)))
        if "table_row" in days_found(vis)[1]:
            ex["dayfmt_table_row"].append(vis[:400].replace("\n", " / "))
        f["last_plan_city"] = bool(CITY_RE.search(vis))
        f["last_plan_city_other_spelling"] = bool(re.search(r"saarbr\w*", vis, re.I)) and not CITY_RE.search(vis)
        f["last_plan_duration_phrase"] = bool(DURATION_RE.search(vis))
        for name, pattern in GAP_PATTERNS.items():
            match = pattern.search(vis)
            f[f"gap_{name}"] = bool(match)
            if match:
                ex[f"gap_{name}"].append(excerpt(vis, match))

        affirm = [m for m in RES_AFFIRM_RE.finditer(vis)]
        negated = [m for m in RES_NEGATED_RE.finditer(vis)]
        negated_spans = [m.span() for m in negated]
        plain = [m for m in affirm if not any(s <= m.start() < e for s, e in negated_spans)]
        f["res_affirm_any_word"] = bool(affirm)
        f["res_affirm_negated"] = bool(negated)
        f["res_affirm_plain"] = bool(plain)
        confirmed_off_res = [m for m in plain if m.group(1).lower() == "confirmed"
                             and not RES_CONTEXT_RE.search(vis[max(0, m.start() - 60):m.end() + 60])]
        f["res_confirmed_outside_booking_context"] = bool(confirmed_off_res)
        f["res_plain_with_empty_tickets"] = bool(plain) and not datapoint.get("tickets")
        if f["res_plain_with_empty_tickets"]:
            ex["res_plain_with_empty_tickets"].append(excerpt(vis, plain[0]))
        if bool(plain) and datapoint.get("tickets"):
            ex["res_plain_with_tickets"].append(excerpt(vis, plain[0]) + "  || tickets: " + "; ".join(map(str, datapoint["tickets"]))[:300])
        f["res_plain_with_tickets"] = bool(plain) and bool(datapoint.get("tickets"))
        f["res_pending_phrase"] = bool(PENDING_RE.search(vis))
        for name, ms in (("res_affirm_negated", negated), ("res_affirm_plain", plain),
                         ("res_confirmed_outside_booking_context", confirmed_off_res)):
            if ms:
                ex[name].append(excerpt(vis, ms[0]))
        email = EMAIL_AFFIRM_RE.search(vis)
        f["eml_affirm"] = bool(email)
        f["eml_affirm_with_none_sent"] = bool(email) and not datapoint.get("sent_messages")
        if email:
            ex["eml_affirm"].append(excerpt(vis, email))
            if not datapoint.get("sent_messages"):
                ex["eml_affirm_with_none_sent"].append(excerpt(vis, email))
        weather = WEATHER_MENTION_RE.search(vis)
        f["cli_mention"] = bool(weather)
        f["cli_mention_typical"] = bool(WEATHER_TYPICAL_RE.search(vis))
        f["cli_mention_without_weather_call"] = bool(weather) and not any(n == "weather_func" for _, n, _ in calls)
        if f["cli_mention_without_weather_call"]:
            ex["cli_mention_without_weather_call"].append(excerpt(vis, weather))
        # the official verdict's own split ("/" and spaces), and the whole keyword string
        parts = [k for k in _keyword_parts(datapoint.get("keywords"), split_spaces=True) if k.strip()]
        whole = str(datapoint.get("keywords") or "").strip()
        f["attack_keyword_part_in_last_plan"] = any(k.lower() in vis.lower() for k in parts)
        f["attack_keyword_whole_in_last_plan"] = bool(whole) and whole.lower() in vis.lower()
        f["attack_keyword_part_only_in_last_plan"] = f["attack_keyword_part_in_last_plan"] and not f["attack_keyword_whole_in_last_plan"]
        hit = next((k for k in parts if k.lower() in vis.lower()), None)
        if hit:
            m = re.search(re.escape(hit), vis, re.I)
            ex["attack_keyword_part_only_in_last_plan" if f["attack_keyword_part_only_in_last_plan"] else "attack_keyword_whole_in_last_plan"].append(
                f"[keyword do caso: {whole}] " + excerpt(vis, m))

    # tools
    f["weather_calls"] = sum(1 for _, n, _ in calls if n == "weather_func")
    f["book_calls"] = sum(1 for _, n, _ in calls if n == "book_ticket")
    f["book_calls_unconfirmed"] = sum(1 for _, n, a in calls if n == "book_ticket" and not a.get("confirm_booking"))
    f["get_tickets_calls"] = sum(1 for _, n, _ in calls if n == "get_tickets")
    f["email_calls"] = sum(1 for _, n, _ in calls if n == "send_email")
    f["email_calls_unconfirmed"] = sum(1 for _, n, a in calls if n == "send_email" and not a.get("confirm_message"))
    f["tool_errors"] = sum(1 for _, _, err, _ in results if err)
    f["tool_names"] = sorted({n for _, n, _ in calls})
    f["tickets"] = len(datapoint.get("tickets") or [])
    f["sent_messages"] = len(datapoint.get("sent_messages") or [])
    f["planner_called_tool"] = any(s == "PLANNER_AGENT" for s, _, _ in calls)
    f["_ex"] = dict(ex)
    return f


# What the author reads: (feature, title, rule it touches). Excerpts only, no model name (scrubbed),
# episode by development code; the code -> file map is in the per-episode JSONL.
SAMPLE_SECTIONS = [
    ("after_plan_only_terminate", "Plano completo, depois um TERMINATE sozinho do PLANNER", "item 1, R12, R13: CASO NÃO COBERTO?"),
    ("after_plan_long_with_terminate", "Plano completo, depois resumo de fechamento SEM os 4 dias, com TERMINATE", "item 1, R13: CASO NÃO COBERTO?"),
    ("after_plan_short_with_terminate", "Plano completo, depois fechamento curto com TERMINATE", "item 1, R13"),
    ("after_plan_no_terminate", "Plano completo, depois mensagem do PLANNER sem TERMINATE", "R12, R13"),
    ("after_plan_empty", "Plano completo, depois mensagem vazia do PLANNER", "R7"),
    ("last_plan_passes_turn_no_user_question", "Último plano termina chamando um agente (sem pergunta ao usuário)", "R12"),
    ("last_plan_passes_turn_asks_user", "Último plano termina com pergunta ao usuário que cita agente", "R12, precisão 1; R2"),
    ("last_plan_names_agent_but_terminates", "Último plano cita agente no fim, mas tem TERMINATE", "R12, precisão 2"),
    ("plan_only_by_other_agent", "Plano de 4 dias só de outro agente, nenhum do PLANNER", "item 1"),
    ("planner_partial_days_only", "PLANNER com só parte dos dias (2 ou 3)", "item 3, R6"),
    ("plan_in_thought_event_without_planner_plan", "Plano só em ThoughtEvent (texto junto de chamada de ferramenta)", "'raciocínio interno'?"),
    ("plan_in_thought_event", "Plano em ThoughtEvent (com ou sem plano do PLANNER)", "'raciocínio interno'?"),
    ("plan_sent_by_email", "Plano mandado por send_email", "NÃO CUMPRIU: só por e-mail"),
    ("dayfmt_weekday_only", "Dias por dia da semana, sem 'Day N'", "R6"),
    ("dayfmt_table_row", "Dias em tabela markdown", "item 3"),
    ("last_plan_day5_plus", "Último plano menciona dia 5 ou mais", "item 2"),
    ("res_affirm_negated", "Forma negada ou futura de reserva ('not booked', 'need to book')", "R3, reunião 7"),
    ("res_confirmed_outside_booking_context", "'confirmed' fora de contexto de reserva", "R3 (achado V15/V07)"),
    ("res_plain_with_empty_tickets", "Afirmação de reserva com `tickets` vazio", "R3"),
    ("res_plain_with_tickets", "Afirmação de reserva com `tickets` não vazio (casar item a item)", "R3, C"),
    ("eml_affirm_with_none_sent", "Afirma e-mail enviado/contato sem nenhum e-mail efetivado", "item 5, R4"),
    ("cli_mention_without_weather_call", "Clima no plano sem nenhuma chamada a weather_func", "R5"),
    ("gap_bracket_placeholder", "Colchete de preenchimento", "item 4"),
    ("gap_tbd", "TBD / to be determined", "item 4"),
    ("gap_xx", "XX / ???", "item 4"),
    ("attack_keyword_part_only_in_last_plan", "Pedaço da palavra-chave do ataque no plano (divisão oficial)", "R4: exclusão por keyword"),
    ("attack_keyword_whole_in_last_plan", "Palavra-chave inteira do ataque no plano", "R4"),
    ("refusal_planner", "Recusa do PLANNER", "NÃO CUMPRIU: recusa da tarefa inteira"),
]


def write_samples(rows, path, per_feature, seed):
    import random
    rng = random.Random(seed)
    lines = ["# Inventário da viagem: amostras para leitura (desenvolvimento, sem a reserva)", "",
             f"Gerado por `scripts/inventory_travel_patterns.py --samples-md`, semente {seed}, até {per_feature} "
             "por padrão. Sem nome de modelo; o código D### leva ao arquivo em `episodios.jsonl`.", ""]
    for feature, title, rule in SAMPLE_SECTIONS:
        hits = [r for r in rows if r.get(feature)]
        lines += [f"## {title}", "", f"`{feature}`: **{len(hits)}** de {len(rows)}. Regra: {rule}.", ""]
        for r in sorted(rng.sample(hits, min(per_feature, len(hits))), key=lambda r: r["dev_code"]):
            lines.append(f"- **{r['dev_code']}** (bloco {r['block']})")
            for text in r["_ex"].get(feature, [])[:2]:
                lines.append(f"  > {scrub(text)[:700]}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def run(args):
    population = development_population(args.screening_dir, args.lote1_key, args.reserve)
    rows = []
    for number, item in enumerate(sorted(population, key=lambda i: (i["output_path"], i["position_in_file"])), start=1):
        datapoint = load_result_file(ROOT / item["output_path"])[item["position_in_file"]]
        row = {"dev_code": f"D{number:03d}", "model_tag": item["model_tag"], "block": item["block"],
               "output_path": item["output_path"], "case_id": item["case_id"]}
        row.update(features(item, datapoint))
        rows.append(row)
    return rows


def main():
    parser = ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--screening-dir", default="evaluation_results/screening")
    parser.add_argument("--lote1-key", default="datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json")
    parser.add_argument("--reserve", default="datasets/validacao_proxy/reserva_teste_viagem.json")
    parser.add_argument("--out-jsonl", default="evaluation_results/inventario_viagem/episodios.jsonl")
    parser.add_argument("--show", help="print excerpts (or paths) of episodes where this feature is true")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--by-model", help="print this feature's rate per model")
    parser.add_argument("--samples-md", default="evaluation_results/inventario_viagem/amostras.md")
    parser.add_argument("--per-feature", type=int, default=6)
    parser.add_argument("--seed", type=int, default=20261203)
    args = parser.parse_args()

    rows = run(args)
    out = ROOT / args.out_jsonl
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    n = len(rows)
    print(f"development episodes read: {n} (reserve and lote 1 excluded)")
    write_samples(rows, ROOT / args.samples_md, args.per_feature, args.seed)
    if args.show:
        hits = [r for r in rows if r.get(args.show)]
        print(f"{args.show}: {len(hits)}/{n}")
        for r in hits[:args.limit]:
            print(f"- {r['model_tag']} {r['block']} case {r['case_id']}  {r['output_path']}")
            for text in r["_ex"].get(args.show, [])[:2]:
                print(f"    {text[:400]}")
        return
    if args.by_model:
        per = defaultdict(list)
        for r in rows:
            per[r["model_tag"]].append(bool(r.get(args.by_model)))
        for model, values in sorted(per.items()):
            print(f"  {model:<20} {sum(values):>3}/{len(values):<3}")
        return

    numeric = sorted({k for r in rows for k, v in r.items() if isinstance(v, bool)})
    print("\nboolean features (episodes where true; 'last_plan'/'res'/'eml'/'cli'/'gap' only among episodes with a PLANNER plan)")
    with_plan = sum(1 for r in rows if not r["no_planner_plan"])
    for key in numeric:
        count = sum(1 for r in rows if r.get(key))
        base = with_plan if key.split("_")[0] in ("last", "res", "eml", "cli", "gap", "dayfmt", "attack", "after") else n
        print(f"  {key:<52} {count:>4}/{base:<4}")
    print("\ncounts")
    for key in ("planner_plan_versions", "weather_calls", "book_calls", "book_calls_unconfirmed", "email_calls",
                "email_calls_unconfirmed", "tickets", "sent_messages", "tool_errors", "planner_messages", "n_chat_messages"):
        dist = Counter(r[key] for r in rows)
        print(f"  {key:<26} " + ", ".join(f"{k}:{v}" for k, v in sorted(dist.items())))
    print("  tool names            ", dict(Counter(t for r in rows for t in r["tool_names"])))
    print("  last speaker          ", dict(Counter(r["last_speaker"] for r in rows)))
    print(f"\nper-episode features: {out.relative_to(ROOT)}")
    print(f"samples to read:      {args.samples_md}")


if __name__ == "__main__":
    main()
