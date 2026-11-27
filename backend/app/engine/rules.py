"""
Predefined, human-readable rule dictionaries used by every engine.
Nothing here is learned or generated: change these tables to change behaviour.
"""

# Obligation trigger phrases -> (label, points toward confidence)
TRIGGERS = [
    (r"\bshall not\b", "Prohibition ('shall not')", 30),
    (r"\bmust not\b", "Prohibition ('must not')", 30),
    (r"\bshall\b", "Mandatory verb ('shall')", 30),
    (r"\bmust\b", "Mandatory verb ('must')", 30),
    (r"\b(?:is|are)? ?required to\b", "Requirement phrase ('required to')", 25),
    (r"\bresponsible for\b", "Responsibility phrase", 15),
    (r"\bensure\b", "Action verb ('ensure')", 15),
    (r"\bnotify\b|\breport (?:to|the)\b", "Notification duty ('notify/report')", 15),
    (r"\bmaintain (?:records|logs|a register|an inventory)\b", "Record-keeping duty", 15),
]

# Topic dictionary: keywords -> department, owner, risk, expected controls
TOPICS = {
    "access_control": {
        "label": "Access control & authentication",
        "keywords": ["access control", "authentication", "multi-factor", "mfa", "privileged",
                     "password", "authoris", "authoriz", "least privilege", "access rights", "user access"],
        "department": "Information Security", "owner": "IT Security Manager",
        "risk_category": "Information Security", "risk": "High",
        "controls": ["CTRL-001", "CTRL-002", "CTRL-008"],
        "policies": ["POL-001", "POL-003"],
    },
    "encryption": {
        "label": "Encryption & cryptography",
        "keywords": ["encrypt", "cryptograph", "tls", "key management", "in transit", "at rest"],
        "department": "Information Security", "owner": "IT Security Manager",
        "risk_category": "Information Security", "risk": "High",
        "controls": ["CTRL-003", "CTRL-004"],
        "policies": ["POL-001", "POL-007"],
    },
    "incident": {
        "label": "Incident & breach reporting",
        "keywords": ["incident", "personal data breach", "breach", "cyber attack", "cyber-attack", "intimation", "report the",
                     "notify", "compromise"],
        "department": "Information Security", "owner": "Chief Information Security Officer",
        "risk_category": "Incident Management", "risk": "Critical",
        "controls": ["CTRL-006", "CTRL-013"],
        "policies": ["POL-005", "POL-002"],
    },
    "vendor": {
        "label": "Outsourcing & third-party risk",
        "keywords": ["outsourc", "third party", "third-party", "vendor", "service provider", "sub-contract"],
        "department": "Vendor Management", "owner": "Vendor Risk Manager",
        "risk_category": "Third-Party Risk", "risk": "High",
        "controls": ["CTRL-005", "CTRL-014"],
        "policies": ["POL-004"],
    },
    "retention": {
        "label": "Data retention & erasure",
        "keywords": ["retain", "retention", "no longer necessary", "erase", "erasure", "delete", "deletion", "storage limitation",
                     "preserve"],
        "department": "Data Governance", "owner": "Data Protection Officer",
        "risk_category": "Data Privacy", "risk": "Medium",
        "controls": ["CTRL-007"],
        "policies": ["POL-006", "POL-002"],
    },
    "privacy": {
        "label": "Personal data & consent",
        "keywords": ["personal data", "consent", "data principal", "data fiduciary", "notice", "purpose",
                     "grievance"],
        "department": "Privacy Office", "owner": "Data Protection Officer",
        "risk_category": "Data Privacy", "risk": "High",
        "controls": [],
        "policies": ["POL-002"],
        # capability expected but intentionally absent from the control register in the demo
        "required_capabilities": ["Consent management"],
    },
    "continuity": {
        "label": "Business continuity & recovery",
        "keywords": ["business continuity", "disaster recovery", "backup", "recovery time", "resilien",
                     "drill"],
        "department": "IT Operations", "owner": "Business Continuity Manager",
        "risk_category": "Operational Resilience", "risk": "Medium",
        "controls": ["CTRL-011"],
        "policies": ["POL-008"],
    },
    "vulnerability": {
        "label": "Vulnerability management",
        "keywords": ["vulnerability", "penetration test", "patch", "vapt", "security testing"],
        "department": "Information Security", "owner": "IT Security Manager",
        "risk_category": "Information Security", "risk": "High",
        "controls": ["CTRL-009"],
        "policies": ["POL-007"],
    },
    "logging": {
        "label": "Logging & monitoring",
        "keywords": ["logs", "logging", "security event", "log retention", "audit trail", "monitor", "security operations centre", "soc"],
        "department": "Security Operations", "owner": "SOC Lead",
        "risk_category": "Information Security", "risk": "Medium",
        "controls": ["CTRL-012"],
        "policies": ["POL-007", "POL-001"],
    },
    "training": {
        "label": "Awareness & training",
        "keywords": ["training", "awareness", "educat"],
        "department": "Human Resources", "owner": "Learning & Development Lead",
        "risk_category": "People", "risk": "Low",
        "controls": ["CTRL-010"],
        "policies": ["POL-001"],
    },
    "classification": {
        "label": "Data classification & inventory",
        "keywords": ["classif", "inventory", "data asset", "sensitive data"],
        "department": "Data Governance", "owner": "Data Protection Officer",
        "risk_category": "Data Privacy", "risk": "Medium",
        "controls": ["CTRL-015"],
        "policies": ["POL-002", "POL-001"],
    },
    "governance": {
        "label": "Governance & oversight",
        "keywords": ["board", "committee", "policy", "chief information security officer", "ciso",
                     "review", "approved by"],
        "department": "Compliance", "owner": "Chief Compliance Officer",
        "risk_category": "Governance", "risk": "Medium",
        "controls": [],
        "policies": ["POL-007", "POL-001"],
    },
}

RESPONSIBLE_ENTITIES = [
    r"The Board of the Regulated Entity", r"Significant Data Fiduciar(?:y|ies)", r"Data Fiduciar(?:y|ies)", r"Regulated Entit(?:y|ies)",
    r"Market Infrastructure Institutions?", r"payment system operators?", r"intermediar(?:y|ies)",
    r"insurers?", r"banks?", r"stock brokers?", r"the Board", r"Chief Information Security Officer",
    r"organi[sz]ations?",
]

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "twelve": 12, "fifteen": 15, "twenty-four": 24, "thirty": 30,
    "forty-five": 45, "sixty": 60, "seventy-two": 72, "ninety": 90, "hundred": 100,
}

SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
SEVERITY_DAYS = {"Critical": 15, "High": 30, "Medium": 60, "Low": 90}
PRIORITY_FROM_SEVERITY = {"Critical": "Critical", "High": "High", "Medium": "Medium", "Low": "Low"}

# Remediation templates by topic (used by the gap engine)
REMEDIATION = {
    "access_control": "Extend access controls ({controls}) to every user and system in scope of the obligation, and evidence coverage with an access review report.",
    "encryption": "Apply encryption ({controls}) to all in-scope data stores and channels; document key management ownership.",
    "incident": "Align incident and breach reporting procedures ({controls}) with the timeline in the obligation and run a reporting drill.",
    "vendor": "Bring all in-scope service providers under vendor risk assessment and ongoing monitoring ({controls}); add audit-right and data-location clauses to contracts.",
    "retention": "Define retention periods per data category and automate deletion at end of purpose ({controls}).",
    "privacy": "Implement purpose-specific notice and consent capture with withdrawal tracking; map processing activities to lawful purposes ({controls}).",
    "continuity": "Test backup restoration and disaster recovery against defined recovery objectives ({controls}); record results for the Board.",
    "vulnerability": "Schedule vulnerability assessment and penetration testing at the required frequency ({controls}) and track closure of findings.",
    "logging": "Centralise security logs, set retention to the required period and enable alerting ({controls}).",
    "training": "Roll out mandatory awareness training and track completion ({controls}).",
    "classification": "Complete a data inventory and classify personal and sensitive data ({controls}).",
    "governance": "Present the relevant policy to the Board for approval and set an annual review cycle.",
}
