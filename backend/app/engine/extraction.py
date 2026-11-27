"""
Rule-based obligation extraction.

Input: a list of pages [(page_no, text), ...].
Output: a list of obligation dicts, each carrying the exact source sentence,
its clause number and page number, and a transparent confidence breakdown
listing every rule that contributed points.
"""
import re
from .rules import TRIGGERS, TOPICS, RESPONSIBLE_ENTITIES, NUMBER_WORDS

CLAUSE_LINE = re.compile(
    r"^\s*(?:(?:Clause|Section|Para(?:graph)?|Regulation|Article|Rule)\s+)?"
    r"(\d{1,3}(?:\.\d{1,3}){0,3})(?:\s*\([a-z0-9]{1,3}\))?[.):]?\s+(?=[A-Z(])"
)
SUBCLAUSE_LINE = re.compile(r"^\s*\(([a-z]{1,2}|[ivx]{1,4})\)\s+")
SENTENCE_SPLIT = re.compile(r"(?<=[.;])\s+(?=[A-Z(])")
DEFINITION = re.compile(r"\b(?:means|shall mean|includes?)\b[^.]{0,40}$|^\s*\"?[A-Z][\w\s-]{1,40}\"?\s+means\b")

DEADLINE_PATTERNS = [
    (re.compile(r"within\s+(\d+|[a-z-]+)\s*(?:\(\d+\)\s*)?(hours?|working days?|days?|weeks?|months?)", re.I), "within"),
    (re.compile(r"not later than\s+(\d+|[a-z-]+)\s*(?:\(\d+\)\s*)?(hours?|working days?|days?|weeks?|months?)", re.I), "within"),
    (re.compile(r"\b(?:at least\s+)?once (?:in )?(?:a|every|each)\s+(year|quarter|month|half-year)\b", re.I), "frequency"),
    (re.compile(r"\b(annually|quarterly|half-yearly|monthly|semi-annually)\b", re.I), "frequency"),
    (re.compile(r"for (?:a period of )?(?:at least |not less than )?(\d+|[a-z-]+)\s*(?:\(\d+\)\s*)?(years?|days?)", re.I), "retain"),
]
UNIT_HOURS = {"hour": 1, "day": 24, "working day": 24, "week": 168, "month": 720, "year": 8760}


def _num(token: str):
    token = token.lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def find_deadline(text: str):
    """Return (human readable deadline, hours or None, matched phrase)."""
    for pattern, kind in DEADLINE_PATTERNS:
        m = pattern.search(text)
        if not m:
            continue
        if kind == "frequency":
            unit = m.group(1).lower()
            label = {"annually": "Annually", "year": "Annually", "quarterly": "Quarterly", "quarter": "Quarterly",
                     "monthly": "Monthly", "month": "Monthly", "half-yearly": "Half-yearly",
                     "half-year": "Half-yearly", "semi-annually": "Half-yearly"}.get(unit, unit.title())
            return label, None, m.group(0)
        n = _num(m.group(1))
        if n is None:
            continue
        unit = m.group(2).lower().rstrip("s")
        if kind == "retain":
            return f"Retain for {n} {m.group(2).lower()}", None, m.group(0)
        hours = n * UNIT_HOURS.get(unit, 24)
        return f"Within {n} {m.group(2).lower()}", float(hours), m.group(0)
    return None, None, None


MODAL = re.compile(r"\b(?:shall|must|(?:is|are)\s+required to)\b", re.I)


def find_entity(text: str):
    """Look for the responsible entity in the grammatical subject (text before the modal verb)."""
    m = MODAL.search(text)
    subject = text[: m.start()] if m else text
    for pat in RESPONSIBLE_ENTITIES:
        e = re.search(pat, subject, re.I)
        if e:
            return e.group(0)
    return None


def subject_phrase(text: str):
    m = MODAL.search(text)
    if not m:
        return None
    subj = text[: m.start()].strip(" ,")
    subj = re.sub(r"^(?:In the event of [^,]+,\s*)", "", subj, flags=re.I)
    return subj if 0 < len(subj.split()) <= 8 else None


def _kw_regex(kw: str):
    return re.compile(r"\b" + re.escape(kw), re.I)


_TOPIC_RX = {k: [(kw, _kw_regex(kw)) for kw in v["keywords"]] for k, v in TOPICS.items()}


def classify_topic(text: str):
    """Pick the topic with most keyword hits; governance only wins if nothing else matches."""
    scores = {}
    for topic, kws in _TOPIC_RX.items():
        hits = [kw for kw, rx in kws if rx.search(text)]
        if hits:
            scores[topic] = hits
    if not scores:
        return "governance", []
    if re.search(r"\bappoint\b|\bBoard\b[^.]*\bapprove\b", text):
        return "governance", scores.get("governance", ["appoint"])
    specific = {k: v for k, v in scores.items() if k != "governance"}
    pool = specific or scores
    best = max(pool.items(), key=lambda kv: len(kv[1]))
    return best[0], best[1]


def _action_phrase(sentence: str):
    m = re.search(r"\b(?:shall|must|(?:is|are)\s+required to|required to)\s+(not\s+)?(?:also\s+)?(?:be\s+)?(.+)", sentence, re.I)
    if not m:
        m = re.search(r"\b(ensure|notify|maintain)\b(.*)", sentence, re.I)
        if not m:
            return None
        phrase = (m.group(1) + m.group(2))
        negative = False
    else:
        negative = bool(m.group(1))
        phrase = m.group(2)
    phrase = re.split(r";|\.\s*$", phrase.strip())[0].strip().rstrip(".")
    if len(phrase) > 220:
        phrase = phrase[:217].rsplit(" ", 1)[0] + "..."
    if negative:
        phrase = "not " + phrase
    return phrase


def build_interpretation(entity, action, deadline):
    who = entity or "The organisation"
    who = who[0].upper() + who[1:]
    if not action:
        return f"{who} has a compliance duty under this clause; review the source text."
    text = f"{who} must {action[0].lower() + action[1:]}"
    if deadline and deadline.lower() not in text.lower():
        text += f" ({deadline.lower()})"
    return text + "."


def segment(pages):
    """Yield (page_no, clause_no, sentence) for every sentence, tracking the latest clause number."""
    current_clause = None
    for page_no, text in pages:
        if not text:
            continue
        # merge wrapped lines into blocks; a new block starts at a clause/sub-clause marker
        blocks, buf, buf_clause = [], [], current_clause
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            cm = CLAUSE_LINE.match(line)
            sm = SUBCLAUSE_LINE.match(line)
            if cm or sm:
                if buf:
                    blocks.append((buf_clause, " ".join(buf)))
                buf = [line]
                if cm:
                    current_clause = cm.group(1)
                    buf_clause = current_clause
                else:
                    base = (current_clause or "").split("(")[0]
                    buf_clause = f"{base}({sm.group(1)})" if base else f"({sm.group(1)})"
            else:
                buf.append(line)
        if buf:
            blocks.append((buf_clause, " ".join(buf)))
        for clause_no, block in blocks:
            block = CLAUSE_LINE.sub("", block, count=1)
            block = SUBCLAUSE_LINE.sub("", block, count=1)
            for sentence in SENTENCE_SPLIT.split(block):
                s = re.sub(r"\s+", " ", sentence).strip()
                if s:
                    yield page_no, clause_no, s


def score_sentence(sentence: str, clause_no, page_no):
    """Return (is_obligation, confidence, breakdown list)."""
    breakdown = []
    words = len(sentence.split())
    trigger_points = 0
    for pattern, label, pts in TRIGGERS:
        if re.search(pattern, sentence, re.I):
            # only the strongest modal counts fully; supporting triggers add a little
            add = pts if trigger_points == 0 else min(pts, 10)
            trigger_points += add
            breakdown.append({"rule": label, "points": add})
            if trigger_points >= 40:
                break
    if trigger_points == 0:
        return False, 0, []
    if words < 7:
        return False, 0, []
    if DEFINITION.search(sentence) and not re.search(r"\b(shall|must)\b", sentence, re.I):
        return False, 0, []
    score = 30
    breakdown.insert(0, {"rule": "Base score for a sentence containing an obligation trigger", "points": 30})
    score += trigger_points
    if clause_no:
        score += 8
        breakdown.append({"rule": f"Clause number identified ({clause_no})", "points": 8})
    if page_no:
        score += 2
        breakdown.append({"rule": f"Page reference retained (p.{page_no})", "points": 2})
    if find_entity(sentence):
        score += 8
        breakdown.append({"rule": f"Responsible entity named ('{find_entity(sentence)}')", "points": 8})
    topic, hits = classify_topic(sentence)
    if hits and topic != "governance":
        pts = min(10, 4 * len(hits))
        score += pts
        breakdown.append({"rule": f"Topic keywords matched: {', '.join(hits[:4])}", "points": pts})
    dl, _, phrase = find_deadline(sentence)
    if dl:
        score += 5
        breakdown.append({"rule": f"Timeline detected ('{phrase}')", "points": 5})
    if words > 80:
        score -= 6
        breakdown.append({"rule": "Very long sentence; obligation boundary less certain", "points": -6})
    return True, max(0, min(98, score)), breakdown


def extract_obligations(pages, regulation_title="", regulator=""):
    results = []
    for page_no, clause_no, sentence in segment(pages):
        ok, confidence, breakdown = score_sentence(sentence, clause_no, page_no)
        if not ok:
            continue
        topic, _ = classify_topic(sentence)
        t = TOPICS[topic]
        deadline, hours, _ = find_deadline(sentence)
        entity = find_entity(sentence)
        action = _action_phrase(sentence)
        subject = entity or subject_phrase(sentence)
        risk = t["risk"]
        if hours is not None and hours <= 72:
            risk = "Critical"
        required_action = (action[0].upper() + action[1:]) if action else "Review clause and define required action"
        results.append({
            "regulation_title": regulation_title,
            "regulator": regulator,
            "clause_no": clause_no or "Unnumbered",
            "source_text": sentence,
            "interpretation": build_interpretation(subject, action, deadline),
            "required_action": required_action,
            "department": t["department"],
            "owner": t["owner"],
            "deadline": deadline or "Not specified",
            "deadline_hours": hours,
            "topic": topic,
            "risk_category": t["risk_category"],
            "risk_level": risk,
            "responsible_entity": entity or "Not specified",
            "confidence": confidence,
            "confidence_breakdown": breakdown,
            "page_no": page_no,
        })
    return results
