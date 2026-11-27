"""
DEMO DATA – Illustrative, not an official legal interpretation.

The regulatory texts below are SYNTHETIC. They are written in the style of
Indian regulatory circulars so the extraction pipeline has realistic input,
but they are NOT the official text of any RBI, SEBI or IRDAI circular or of
the Digital Personal Data Protection Act, 2023. Reference numbers carry a
DEMO prefix so they cannot be mistaken for real citations.
"""

DEMO_BANNER = ("ILLUSTRATIVE DEMO TEXT - synthetic clauses written for this demonstration. "
               "This is not the official text of any regulation or circular.")

DOCUMENTS = [
    {
        "title": "Digital Payment Security Controls (Illustrative)",
        "regulator": "RBI",
        "reference_no": "DEMO/RBI/DPSC/2025-26/01",
        "publication_date": "2025-04-15",
        "effective_date": "2025-10-01",
        "doc_type": "Master Direction (demo)",
        "pages": [
            DEMO_BANNER + """
Digital Payment Security Controls - Illustrative Directions
1. Applicability
1.1 These illustrative directions apply to all Regulated Entities offering digital payment products to customers.
2. Authentication and access
2.1 Regulated Entities shall implement multi-factor authentication for all users accessing digital payment systems, including customers, employees and administrators.
2.2 Regulated Entities shall review user access rights to payment applications at least once every quarter and revoke access that is no longer required.
""",
            """3. Data protection
3.1 Regulated Entities shall ensure that all payment data is encrypted at rest and in transit using industry-accepted cryptographic standards.
4. Incident reporting
4.1 Regulated Entities must report any cyber security incident affecting digital payment systems to the regulator within six hours of detection.
5. Security testing
5.1 Regulated Entities shall conduct vulnerability assessment and penetration testing of all internet-facing payment applications at least once every half-year.
""",
        ],
    },
    {
        "title": "Outsourcing of Information Technology Services (Illustrative)",
        "regulator": "RBI",
        "reference_no": "DEMO/RBI/ITOS/2025-26/02",
        "publication_date": "2025-09-10",
        "effective_date": "2026-04-01",
        "doc_type": "Master Direction (demo)",
        "pages": [
            DEMO_BANNER + """
Outsourcing of IT Services - Illustrative Directions
2. Governance
2.1 The Board of the Regulated Entity shall approve a policy on outsourcing of IT services and review the policy annually.
3. Due diligence and contracts
3.1 Regulated Entities shall conduct a risk assessment of every service provider before entering into an outsourcing arrangement.
3.2 The outsourcing agreement must provide the Regulated Entity and the regulator with the right to audit the service provider.
""",
            """4. Monitoring
4.1 Regulated Entities shall monitor the security posture of material service providers on an ongoing basis and record the results.
5. Continuity
5.1 Regulated Entities must ensure that each material service provider maintains a business continuity plan and tests it at least once a year.
""",
        ],
    },
    {
        "title": "Cybersecurity and Cyber Resilience Framework (Illustrative)",
        "regulator": "SEBI",
        "reference_no": "DEMO/SEBI/CSCRF/2025/03",
        "publication_date": "2025-12-05",
        "effective_date": "2026-06-30",
        "doc_type": "Circular (demo)",
        "pages": [
            DEMO_BANNER + """
Cybersecurity and Cyber Resilience Framework - Illustrative Circular
2. Governance
2.1 Regulated Entities shall appoint a Chief Information Security Officer responsible for implementing the cyber resilience framework.
3. Detection
3.1 Regulated Entities shall maintain logs of all security events and retain such logs for a period of at least 180 days.
3.2 Regulated Entities shall establish or engage a Security Operations Centre to monitor critical systems on a continuous basis.
""",
            """4. Response
4.1 Regulated Entities must report every cyber security incident to the regulator within six hours of detection.
5. Recovery and awareness
5.1 Regulated Entities shall conduct a cyber resilience drill and test recovery of critical systems at least once a year.
5.2 Regulated Entities shall ensure that all employees complete cyber security awareness training at least once a year.
""",
        ],
    },
    {
        "title": "Information and Cyber Security Guidelines (Illustrative)",
        "regulator": "IRDAI",
        "reference_no": "DEMO/IRDAI/ICS/2026/04",
        "publication_date": "2026-03-20",
        "effective_date": "2026-09-01",
        "doc_type": "Guidelines (demo)",
        "pages": [
            DEMO_BANNER + """
Information and Cyber Security Guidelines - Illustrative
2. Asset management
2.1 Insurers shall classify all information assets, including policyholder data, according to their sensitivity.
3. Access and encryption
3.1 Insurers must implement privileged access management for administrative accounts and record all privileged sessions.
3.2 Insurers shall encrypt policyholder data stored on laptops, removable media and backup tapes.
""",
            """4. Resilience
4.1 Insurers shall take regular backups of critical data and test restoration at least once every quarter.
4.2 Insurers shall report information security incidents to the regulator within six hours of noticing them.
""",
        ],
    },
    {
        "title": "Digital Personal Data Protection Act, 2023 - Obligations Summary (Illustrative)",
        "regulator": "DPDP",
        "reference_no": "DEMO/DPDP/2023/05",
        "publication_date": "2026-07-01",
        "effective_date": "2026-11-13",
        "doc_type": "Act summary (demo)",
        "pages": [
            DEMO_BANNER + """
Personal data protection obligations - Illustrative Demo Clauses (paraphrased, not statutory text)
1.1 A Data Fiduciary shall process personal data only for a lawful purpose for which the Data Principal has given consent.
1.2 A Data Fiduciary shall give the Data Principal a notice describing the personal data and the purpose of processing before requesting consent.
1.3 Organizations must implement appropriate access controls for systems processing sensitive personal data.
""",
            """1.4 A Data Fiduciary shall delete personal data once it is no longer necessary for the specified purpose and shall not retain it beyond that period.
1.5 In the event of a personal data breach, the Data Fiduciary shall notify the Data Protection Board and each affected Data Principal within seventy-two hours.
1.6 A Significant Data Fiduciary shall appoint a Data Protection Officer and undertake a periodic data protection impact assessment of its processing of personal data.
""",
        ],
    },
]

CONTROLS = [
    ("CTRL-001", "Multi-factor authentication", "MFA enforced on login to internal and customer-facing systems.", "IT Security Manager", "Information Security", "Partially Implemented", "Enabled for administrators only; employees and customers use password login", None, "2026-08-12", "EV-IAM-2026-014", ["mfa", "multi-factor", "authentication", "login"]),
    ("CTRL-002", "Periodic access reviews", "Line managers recertify user access to critical applications.", "IT Security Manager", "Information Security", "Partially Implemented", "Reviews run half-yearly; quarterly cycle not yet adopted", None, "2026-06-30", "EV-IAM-2026-009", ["access review", "recertification", "access rights", "user access"]),
    ("CTRL-003", "Encryption at rest", "AES-256 encryption of production databases and file stores.", "IT Security Manager", "Information Security", "Partially Implemented", "Databases encrypted; laptops and backup tapes not yet covered", None, "2026-07-18", "EV-CRY-2026-003", ["encryption", "at rest", "database", "laptops", "backup"]),
    ("CTRL-004", "Encryption in transit", "TLS 1.2+ enforced for all external and internal service traffic.", "IT Security Manager", "Information Security", "Implemented", "", None, "2026-07-18", "EV-CRY-2026-004", ["tls", "in transit", "encryption"]),
    ("CTRL-005", "Vendor risk assessment", "Security and resilience due diligence before onboarding any service provider.", "Vendor Risk Manager", "Vendor Management", "Implemented", "", None, "2026-05-22", "EV-VRM-2026-011", ["vendor", "service provider", "due diligence", "risk assessment", "outsourcing"]),
    ("CTRL-006", "Security incident reporting", "Incidents triaged by the SOC and reported to management and regulators.", "Chief Information Security Officer", "Information Security", "Implemented", "Internal procedure targets regulator intimation within 24 hours", 24, "2026-04-10", "EV-IR-2026-002", ["incident", "reporting", "regulator", "intimation"]),
    ("CTRL-007", "Data retention and deletion", "Retention schedule by data category with automated deletion at end of purpose.", "Data Protection Officer", "Data Governance", "Planned", "Retention schedule drafted; automated deletion not in place", None, "2026-09-02", "EV-DG-2026-001", ["retention", "deletion", "erase", "schedule"]),
    ("CTRL-008", "Privileged access management", "Vaulted credentials and session recording for administrative accounts.", "IT Security Manager", "Information Security", "Implemented", "", None, "2026-08-12", "EV-IAM-2026-015", ["privileged", "administrator", "session", "vault"]),
    ("CTRL-009", "Vulnerability assessment", "Quarterly VAPT of internet-facing applications with tracked remediation.", "IT Security Manager", "Information Security", "Implemented", "", None, "2026-09-15", "EV-VM-2026-006", ["vulnerability", "penetration", "vapt", "patch"]),
    ("CTRL-010", "Employee security training", "Annual mandatory cyber security awareness training for all staff.", "Learning & Development Lead", "Human Resources", "Implemented", "", None, "2026-03-31", "EV-HR-2026-020", ["training", "awareness", "employees"]),
    ("CTRL-011", "Backup and recovery testing", "Daily backups of critical systems with restoration testing.", "Business Continuity Manager", "IT Operations", "Partially Implemented", "Restoration tested annually; DR drill pending for two critical systems", None, "2026-02-14", "EV-BCP-2026-004", ["backup", "restoration", "recovery", "drill", "disaster recovery"]),
    ("CTRL-012", "Data access logging", "Access to systems holding personal data is logged centrally for 180 days.", "SOC Lead", "Security Operations", "Implemented", "", None, "2026-08-01", "EV-SOC-2026-007", ["logs", "logging", "access", "audit trail", "security events", "monitor"]),
    ("CTRL-013", "Data breach notification", "Procedure to notify the Data Protection Board and affected individuals of personal data breaches.", "Data Protection Officer", "Privacy Office", "Not Implemented", "No breach-notification workflow for individuals exists", None, "2026-09-20", "", ["breach", "notification", "data principal", "board"]),
    ("CTRL-014", "Third-party security monitoring", "Continuous external rating and periodic review of vendor security posture.", "Vendor Risk Manager", "Vendor Management", "Partially Implemented", "Covers the top 10 vendors only", None, "2026-06-05", "EV-VRM-2026-013", ["vendor", "monitoring", "security posture", "service provider"]),
    ("CTRL-015", "Data classification", "Information assets labelled Public, Internal, Confidential or Restricted.", "Data Protection Officer", "Data Governance", "Implemented", "", None, "2026-05-10", "EV-DG-2026-005", ["classification", "information assets", "sensitivity", "inventory"]),
]

POLICIES = [
    {
        "id": "POL-001", "name": "Information Security Policy", "version": "4.2", "last_reviewed": "2026-04-30",
        "department": "Information Security",
        "description": "Sets the organisation-wide principles for protecting the confidentiality, integrity and availability of information.",
        "control_refs": ["CTRL-001", "CTRL-003", "CTRL-004", "CTRL-010"],
        "keywords": ["information security", "confidentiality", "integrity", "availability", "security"],
        "sections": [
            {"no": "1.1", "title": "Scope", "tags": [], "text": "This policy applies to all employees, contractors and systems that store or process company or customer information."},
            {"no": "2.1", "title": "Security awareness", "tags": ["breach"], "text": "Every employee must complete security awareness training when joining and at least once a year, and must report suspected security incidents to the Security Operations Centre immediately."},
            {"no": "3.1", "title": "Use of approved systems", "tags": ["third_party", "privacy"], "text": "Customer information may only be stored or processed in systems approved by Information Security and listed in the application inventory. Personal email, personal cloud storage and unapproved external applications must not be used for company or customer data."},
        ],
    },
    {
        "id": "POL-002", "name": "Data Privacy Policy", "version": "2.0", "last_reviewed": "2026-08-15",
        "department": "Privacy Office",
        "description": "Governs collection, use, sharing and erasure of personal data in line with privacy law.",
        "control_refs": ["CTRL-007", "CTRL-013", "CTRL-015"],
        "keywords": ["personal data", "consent", "privacy", "data principal", "notice", "purpose"],
        "sections": [
            {"no": "2.1", "title": "Lawful purpose and consent", "tags": ["privacy"], "text": "Personal data may be collected and used only for a documented purpose for which the customer has given consent, or another lawful ground recorded by the Privacy Office."},
            {"no": "3.1", "title": "Sharing with third parties", "tags": ["third_party", "privacy"], "text": "Customer personal data may be shared with or stored by an external party only where a contract approved by Legal and a vendor risk assessment are in place, and the Privacy Office has approved the transfer."},
            {"no": "4.1", "title": "Personal data breaches", "tags": ["breach", "privacy"], "text": "Any suspected personal data breach must be reported to the Data Protection Officer and the Security Operations Centre immediately; the Data Protection Officer decides on notification to the regulator and affected customers."},
        ],
    },
    {
        "id": "POL-003", "name": "Access Control Policy", "version": "3.1", "last_reviewed": "2026-08-12",
        "department": "Information Security",
        "description": "Defines how access to systems and data is requested, approved, reviewed and removed.",
        "control_refs": ["CTRL-001", "CTRL-002", "CTRL-008"],
        "keywords": ["access control", "authentication", "least privilege", "privileged", "access rights"],
        "sections": [
            {"no": "2.1", "title": "Least privilege", "tags": ["access", "privacy"], "text": "Access to sensitive customer information is granted only to employees whose role requires it, on the approval of the data owner and their line manager. Access is limited to the minimum data needed for the task."},
            {"no": "2.2", "title": "Authentication", "tags": ["access"], "text": "Administrative accounts must use multi-factor authentication. Shared accounts are not permitted."},
            {"no": "3.1", "title": "Access reviews", "tags": ["access"], "text": "Data owners review access to critical applications every six months and remove access that is no longer required."},
        ],
    },
    {
        "id": "POL-004", "name": "Vendor Management Policy", "version": "1.8", "last_reviewed": "2026-05-22",
        "department": "Vendor Management",
        "description": "Covers selection, due diligence, contracting and monitoring of third-party service providers.",
        "control_refs": ["CTRL-005", "CTRL-014"],
        "keywords": ["vendor", "service provider", "outsourcing", "third party", "contract"],
        "sections": [
            {"no": "2.1", "title": "Due diligence", "tags": ["third_party"], "text": "Every new vendor that will access company systems or customer data must pass a vendor risk assessment before the contract is signed."},
            {"no": "3.1", "title": "Contract terms", "tags": ["third_party"], "text": "Contracts with service providers must include confidentiality, data location, breach notification and right-to-audit clauses."},
            {"no": "4.1", "title": "Ongoing monitoring", "tags": ["third_party"], "text": "Material vendors are reviewed at least annually; the Vendor Risk Manager keeps the results in the vendor register."},
        ],
    },
    {
        "id": "POL-005", "name": "Incident Response Policy", "version": "2.3", "last_reviewed": "2026-04-10",
        "department": "Information Security",
        "description": "Describes how security incidents are detected, escalated, contained, reported and reviewed.",
        "control_refs": ["CTRL-006", "CTRL-013"],
        "keywords": ["incident", "breach", "escalation", "reporting", "response"],
        "sections": [
            {"no": "2.1", "title": "Employee responsibilities", "tags": ["breach"], "text": "An employee who discovers or suspects a data breach or security incident must not try to investigate it alone. They must report it immediately to the Security Operations Centre helpdesk, preserve any evidence, and inform their line manager."},
            {"no": "3.1", "title": "Regulatory intimation", "tags": ["breach"], "text": "The Chief Information Security Officer decides whether an incident is reportable and makes regulatory intimations within the timelines set by the applicable regulator."},
        ],
    },
    {
        "id": "POL-006", "name": "Data Retention Policy", "version": "1.2", "last_reviewed": "2026-09-02",
        "department": "Data Governance",
        "description": "Sets retention periods for business records and personal data, and the method of disposal.",
        "control_refs": ["CTRL-007"],
        "keywords": ["retention", "deletion", "records", "erase", "disposal"],
        "sections": [
            {"no": "2.1", "title": "Customer data retention", "tags": ["retention", "privacy"], "text": "Customer personal data is retained only for as long as the account is active plus the period required by law for record keeping, normally eight years for financial transaction records. Data no longer required must be deleted or anonymised."},
            {"no": "3.1", "title": "Secure disposal", "tags": ["retention"], "text": "Electronic records are deleted using approved erasure tools; paper records are shredded. Disposal is logged by Data Governance."},
        ],
    },
    {
        "id": "POL-007", "name": "Cybersecurity Policy", "version": "3.0", "last_reviewed": "2026-01-20",
        "department": "Information Security",
        "description": "Board-approved cyber security and cyber resilience framework covering detection, testing and monitoring.",
        "control_refs": ["CTRL-009", "CTRL-012", "CTRL-006"],
        "keywords": ["cyber", "vulnerability", "monitoring", "logs", "security operations"],
        "sections": [
            {"no": "2.1", "title": "Governance", "tags": [], "text": "The policy is approved by the Board and reviewed annually. The Chief Information Security Officer is accountable for its implementation."},
            {"no": "3.1", "title": "Monitoring and logging", "tags": ["access"], "text": "Security events from critical systems are logged centrally, retained for 180 days and monitored by the Security Operations Centre."},
            {"no": "4.1", "title": "Security testing", "tags": [], "text": "Internet-facing applications undergo vulnerability assessment and penetration testing every quarter."},
        ],
    },
    {
        "id": "POL-008", "name": "Business Continuity Policy", "version": "2.1", "last_reviewed": "2026-02-14",
        "department": "IT Operations",
        "description": "Ensures critical services can continue or recover within agreed objectives after disruption.",
        "control_refs": ["CTRL-011"],
        "keywords": ["business continuity", "disaster recovery", "backup", "resilience", "recovery"],
        "sections": [
            {"no": "2.1", "title": "Backups", "tags": ["continuity"], "text": "Critical data is backed up daily and backups are stored in a separate location. Restoration is tested at least once a year."},
            {"no": "3.1", "title": "Disaster recovery drills", "tags": ["continuity"], "text": "Each critical system has a disaster recovery plan that is tested annually, and results are reported to the Board."},
        ],
    },
]

USERS = [
    ("USR-001", "Ananya Rao", "officer@regulaguard.demo", "Compliance Officer", "Compliance"),
    ("USR-002", "Vikram Mehta", "analyst@regulaguard.demo", "Compliance Analyst", "Compliance"),
    ("USR-003", "Platform Admin", "admin@regulaguard.demo", "Administrator", "IT"),
]
