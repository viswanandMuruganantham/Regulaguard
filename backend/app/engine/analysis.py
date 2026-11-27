"""
Deterministic mapping, gap analysis and policy-assistant engines.
Every score is the sum of named rules so it can be shown to a reviewer.
"""
import re
from datetime import date, timedelta
from .rules import TOPICS, SEVERITY_ORDER, SEVERITY_DAYS, REMEDIATION
from .extraction import classify_topic, _TOPIC_RX

STOP = set("""the and for with that this shall must from such any all are have has been will which their
into within under other also than upon where those these them they each every being made make
there whose when what only more most should would could about after before over between including
entity entities regulated organisation organization""".split())


def stem(w: str) -> str:
    for suf in ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def terms(text: str) -> set:
    return {stem(w) for w in re.findall(r"[a-z][a-z-]{3,}", (text or "").lower()) if w not in STOP}


def all_topics(text: str):
    found = []
    for topic, kws in _TOPIC_RX.items():
        if any(rx.search(text) for _, rx in kws):
            found.append(topic)
    return found


# --------------------------------------------------------------------------- mapping
def map_obligation(obl: dict, policies: list, controls: list):
    """Return (mappings, missing) for one obligation."""
    text = obl["source_text"]
    primary = obl.get("topic") or classify_topic(text)[0]
    secondary = [t for t in all_topics(text) if t != primary and t != "governance"]
    obl_terms = terms(text + " " + (obl.get("required_action") or ""))
    out = []

    def score_target(kind, target):
        reasons, score = [], 0.0
        key = "policies" if kind == "policy" else "controls"
        expected_primary = target["id"] in TOPICS[primary][key]
        expected_secondary = [t for t in secondary if target["id"] in TOPICS[t][key]]
        if expected_primary:
            score += 0.55
            reasons.append(f"Topic dictionary: '{TOPICS[primary]['label']}' expects this {kind} (+0.55)")
        elif expected_secondary:
            score += 0.25
            reasons.append(f"Secondary topic '{TOPICS[expected_secondary[0]]['label']}' expects this {kind} (+0.25)")
        kw = target.get("keywords") or []
        tgt_text = " ".join([target.get("name", ""), target.get("description", ""), " ".join(kw)])
        shared = sorted(obl_terms & terms(tgt_text))
        if shared:
            pts = min(0.30, 0.06 * len(shared))
            score += pts
            reasons.append(f"Shared terms: {', '.join(shared[:6])} (+{pts:.2f})")
        if target.get("department") == obl.get("department"):
            score += 0.10
            reasons.append("Same responsible department (+0.10)")
        return round(min(score, 0.99), 2), reasons, shared

    for kind, items, limit in (("policy", policies, 3), ("control", controls, 4)):
        scored = []
        for t in items:
            s, reasons, shared = score_target(kind, t)
            if s >= 0.40:
                scored.append((s, t, reasons))
        scored.sort(key=lambda x: (-x[0], x[1]["id"]))
        for s, t, reasons in scored[:limit]:
            out.append({"target_type": kind, "target_id": t["id"], "score": s, "rationale": reasons})

    control_ids = {c["id"]: c for c in controls}
    mapped_controls = {m["target_id"] for m in out if m["target_type"] == "control"}
    missing = []
    for cid in TOPICS[primary]["controls"]:
        if cid not in control_ids:
            missing.append({"id": cid, "name": cid, "reason": "Expected control is not in the control register"})
        elif cid not in mapped_controls:
            missing.append({"id": cid, "name": control_ids[cid]["name"], "reason": "Expected control not mapped"})
    for cap in TOPICS[primary].get("required_capabilities", []):
        missing.append({"id": None, "name": cap, "reason": "No control in the register provides this capability"})
    return out, missing


# --------------------------------------------------------------------------- gap analysis
def _bump(sev, steps=1):
    i = min(len(SEVERITY_ORDER) - 1, SEVERITY_ORDER.index(sev) + steps)
    return SEVERITY_ORDER[i]


def assess(obl: dict, mapped_controls: list, mapped_policies: list, missing: list, reference_date: date,
           mapping_scores: list):
    """Classify compliance for one obligation from the state of its mapped controls."""
    reasons = []
    implemented = [c for c in mapped_controls if c["status"] == "Implemented"]
    partial = [c for c in mapped_controls if c["status"] == "Partially Implemented"]
    absent = [c for c in mapped_controls if c["status"] in ("Not Implemented", "Planned")]
    capability_gaps = [m for m in missing if m["id"] is None]

    if not mapped_controls and not mapped_policies:
        status = "Non-Compliant"
        reasons.append("No internal policy or control addresses this obligation.")
    elif not mapped_controls and not TOPICS.get(obl.get("topic"), {}).get("controls") and not capability_gaps:
        status = "Compliant"
        reasons.append("Policy-level obligation addressed by " + ", ".join(mapped_policies) + "; no operating control is expected.")
    elif not mapped_controls:
        status = "Non-Compliant"
        reasons.append("A policy refers to this area but no operating control implements it.")
        for g in capability_gaps:
            reasons.append(f"Missing capability: {g['name']}.")
    elif absent and not implemented and not partial:
        status = "Non-Compliant"
        reasons.append("All mapped controls are not yet implemented: " + ", ".join(f"{c['id']} {c['name']}" for c in absent) + ".")
    elif partial or absent or capability_gaps:
        status = "Partially Compliant"
        for c in partial:
            note = f" ({c['coverage_note']})" if c.get("coverage_note") else ""
            reasons.append(f"{c['id']} {c['name']} is only partially implemented{note}.")
        for c in absent:
            reasons.append(f"{c['id']} {c['name']} is {c['status'].lower()}.")
        for g in capability_gaps:
            reasons.append(f"Missing capability: {g['name']}.")
    else:
        status = "Compliant"
        reasons.append("All mapped controls are implemented: " + ", ".join(c["id"] for c in implemented) + ".")

    # timeline check: obligation deadline vs control SLA
    hours = obl.get("deadline_hours")
    if hours:
        for c in mapped_controls:
            if c.get("sla_hours") and c["sla_hours"] > hours:
                reasons.append(f"{c['id']} works to a {int(c['sla_hours'])}-hour timeline but the obligation requires {obl['deadline'].lower()}.")
                if status == "Compliant":
                    status = "Partially Compliant"

    base = obl.get("risk_level") or "Medium"
    if status == "Non-Compliant":
        severity = _bump(base)
    elif status == "Partially Compliant":
        severity = base
    else:
        severity = "Low"

    avg_map = (sum(mapping_scores) / len(mapping_scores)) if mapping_scores else 0.3
    confidence = int(round(0.5 * (obl.get("confidence") or 50) + 0.5 * avg_map * 100))

    controls_txt = ", ".join(f"{c['id']}" for c in mapped_controls) or "new control required"
    if status == "Compliant":
        recommendation = "No remediation required. Retain current evidence and re-test at next control review."
    else:
        recommendation = REMEDIATION.get(obl.get("topic"), "Define and implement a control for this obligation.").format(controls=controls_txt)

    days = SEVERITY_DAYS[severity]
    due = reference_date + timedelta(days=days)
    if hours and hours >= 24 * 7:
        due = min(due, reference_date + timedelta(hours=hours))
    return {
        "status": status,
        "severity": severity,
        "confidence": confidence,
        "gap_description": " ".join(reasons),
        "recommendation": recommendation,
        "due_date": due.isoformat(),
    }


def action_title(obl: dict, finding: dict):
    topic = TOPICS.get(obl.get("topic"), {}).get("label", "Compliance")
    verb = "Close gap" if finding["status"] == "Non-Compliant" else "Strengthen"
    return f"{verb}: {topic} ({obl['regulator']} clause {obl['clause_no']})"


# --------------------------------------------------------------------------- policy assistant
# Question intents: matched as whole words (plurals and -ed/-ing allowed), so "app" does not match "apply".
INTENTS = {
    "overview": ["what policies", "which policies", "policies available", "available policies", "list of policies",
                 "list policies", "list all policies", "policy handbook", "all policies", "about policies", "about the policies",
                 "what policy documents"],
    "retention": ["how long", "retain", "retention", "keep", "kept", "store for", "delete", "erase"],
    "breach": ["breach", "incident", "leak", "hacked", "phishing", "suspicious", "malware", "virus", "lost", "stolen",
               "compromised", "discover", "clicked", "cyber attack"],
    "access": ["who can access", "access", "permission", "privileged", "password", "mfa", "multi-factor",
               "authentication", "administrator", "admin", "shared account", "login", "log in"],
    "third_party": ["external", "third party", "third-party", "vendor", "cloud", "outside", "personal device",
                    "personal email", "google drive", "dropbox", "whatsapp", "usb", "application", "app", "tool",
                    "share with", "service provider", "contract", "outsource", "outsourcing"],
    "privacy": ["personal data", "consent", "customer data", "privacy"],
    "continuity": ["backup", "back up", "disaster", "outage", "continuity", "recovery", "restore", "restoration"],
    "training": ["training", "awareness", "course"],
    "testing": ["penetration", "pen test", "vapt", "vulnerability", "security testing"],
    "logging": ["log", "logs", "logging", "monitor", "monitoring", "security events"],
    "disposal": ["dispose", "disposal", "shred", "destroy", "old records", "paper records", "wipe"],
    "governance": ["who approves", "who approved", "approved by", "board", "ciso", "accountable", "who decides", "regulator"],
}
_INTENT_RX = {k: [re.compile(r"\b" + re.escape(kw) + r"(?:s|es|ed|d|ing)?\b") for kw in kws] for k, kws in INTENTS.items()}

# Topic tags per handbook section, applied in addition to tags stored with the policy,
# so existing databases benefit without re-seeding.
SECTION_TAGS = {
    ("POL-001", "2.1"): ["training", "breach"],
    ("POL-001", "3.1"): ["third_party", "privacy"],
    ("POL-002", "2.1"): ["privacy"],
    ("POL-002", "3.1"): ["third_party", "privacy"],
    ("POL-002", "4.1"): ["breach", "privacy"],
    ("POL-003", "2.1"): ["access", "privacy"],
    ("POL-003", "2.2"): ["access"],
    ("POL-003", "3.1"): ["access"],
    ("POL-004", "2.1"): ["third_party"],
    ("POL-004", "3.1"): ["third_party"],
    ("POL-004", "4.1"): ["third_party"],
    ("POL-005", "2.1"): ["breach"],
    ("POL-005", "3.1"): ["breach", "governance"],
    ("POL-006", "2.1"): ["retention", "privacy"],
    ("POL-006", "3.1"): ["retention", "disposal"],
    ("POL-007", "2.1"): ["governance"],
    ("POL-007", "3.1"): ["logging", "retention"],
    ("POL-007", "4.1"): ["testing"],
    ("POL-008", "2.1"): ["continuity"],
    ("POL-008", "3.1"): ["continuity"],
}
FALLBACK = ("I could not find an approved policy section that answers this question. "
            "Please contact the Compliance Department.")


def _overview(policies):
    approved = [p for p in policies if p.get("status") == "Approved"]
    lines = [f"The approved policy handbook contains {len(approved)} policies:"]
    for p in approved:
        lines.append(f"{p['id']} {p['name']} (v{p.get('version', '')}, {p.get('department', '')}): {p.get('description', '')}")
    lines.append("Ask about a specific situation, for example how long customer data is kept, "
                 "or what to do after a data breach, to get the exact section.")
    cites = [{"policy_id": p["id"], "policy_name": p["name"], "section": "All", "section_title": "Overview",
              "score": 0, "matched_terms": [], "matched_intents": ["overview"]} for p in approved]
    return {"answered": True, "answer": "\n\n".join(lines), "citations": cites, "intents": ["overview"]}


def answer_question(question: str, policies: list):
    q = question.lower()
    intents = [k for k, rxs in _INTENT_RX.items() if any(rx.search(q) for rx in rxs)]
    if "overview" in intents:
        return _overview(policies)
    q_terms = terms(question)
    candidates = []
    for p in policies:
        if p.get("status") != "Approved":
            continue
        for sec in p.get("sections") or []:
            sec_terms = terms(sec.get("title", "") + " " + sec.get("text", ""))
            shared = q_terms & sec_terms
            tags = set(sec.get("tags") or []) | set(SECTION_TAGS.get((p["id"], str(sec.get("no"))), []))
            intent_hits = [i for i in intents if i in tags]
            score = len(shared) + 3 * len(intent_hits)
            if (intent_hits and score >= 3) or (len(shared) >= 3 and score >= 4):
                candidates.append((score, p, sec, sorted(shared), intent_hits))
    candidates.sort(key=lambda c: -c[0])
    if not candidates:
        return {"answered": False, "answer": FALLBACK, "citations": [], "intents": intents}
    top = candidates[:2] if len(candidates) > 1 and candidates[1][0] >= candidates[0][0] - 1 else candidates[:1]
    parts, cites = [], []
    for score, p, sec, shared, ih in top:
        parts.append(f"Under {p['name']} ({p['id']}), section {sec['no']} \u201c{sec['title']}\u201d: {sec['text']}")
        cites.append({"policy_id": p["id"], "policy_name": p["name"], "section": sec["no"],
                      "section_title": sec["title"], "score": score, "matched_terms": shared[:8],
                      "matched_intents": ih})
    return {"answered": True, "answer": "\n\n".join(parts), "citations": cites, "intents": intents}
