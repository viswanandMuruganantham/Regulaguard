# RegulaGuard – Regulatory Intelligence & Compliance Copilot

RegulaGuard helps Indian regulated organisations turn regulatory circulars (RBI, SEBI, IRDAI, DPDP Act 2023) into tracked compliance work. It extracts obligations from PDFs, maps them to internal policies and controls, detects gaps, drafts remediation tasks, and requires a Compliance Officer to approve, edit or reject every finding. Every step lands in an append-only audit trail.

> **DEMO DATA – Illustrative, not an official legal interpretation.** The five preloaded documents are synthetic text written for this demo. Their reference numbers carry a `DEMO/` prefix and they are not the text of any RBI, SEBI, IRDAI or DPDP instrument.

**Obligation extraction, mapping and gap analysis use no AI.** They are deterministic rules (regular expressions, keyword dictionaries, topic-to-control tables, template recommendations), and every score in the UI is the sum of named rule points that you can inspect.

The **Employee Policy Assistant** works in two modes:
- **Without a key (default):** rule-based search of the approved handbook, quoting sections with citations.
- **With a free Google Gemini API key (optional):** answers far more questions in natural language. Handbook answers carry policy and section citations, which the server checks against the real handbook (invented citations are removed). Questions the handbook doesn't cover get general guidance labelled "not company policy". If the AI is unavailable or the free quota runs out, the rule-based search answers instead.

> If your hackathon rules forbid external AI services, leave `GEMINI_API_KEY` unset and the app makes no AI calls.

## Demo accounts

| Email | Role | Can review findings |
|---|---|---|
| officer@regulaguard.demo | Compliance Officer | Yes |
| analyst@regulaguard.demo | Compliance Analyst | No (uploads, tasks) |
| admin@regulaguard.demo | Administrator | Yes |

The password is the `DEMO_PASSWORD` environment variable (local default `Demo@2026`). Set your own value in production; it is not stored in the repository.

## Project structure

```
regulaguard/
├── backend/                  FastAPI + SQLite (local) / Postgres (production)
│   ├── app/
│   │   ├── main.py           REST API (Swagger at /docs)
│   │   ├── services.py       Business logic, review workflow, audit logging
│   │   ├── db.py             SQLite / Postgres connection layer
│   │   ├── schema.py         Tables + append-only triggers on audit/review tables
│   │   ├── seed.py           Loads demo data through the real pipeline
│   │   ├── seed_data.py      Synthetic documents, 8 policies, 15 controls, users
│   │   └── engine/
│   │       ├── rules.py      Trigger phrases, topic dictionaries, remediation templates
│   │       ├── extraction.py Clause/page segmentation, obligation detection, confidence
│   │       └── analysis.py   Mapping scores, gap classification, policy assistant
│   ├── init_db.py            Create tables
│   ├── seed_db.py            Load demo data (--reset to start over)
│   ├── export_register.py    Export obligations/findings/actions to Excel (pandas + openpyxl)
│   ├── samples/              A demo circular PDF for testing uploads
│   ├── tests/test_engine.py
│   └── requirements.txt
├── frontend/                 React + Vite + Tailwind + Recharts + Lucide
│   ├── src/pages/            Dashboard, Documents, Obligations, Mapping, Gaps,
│   │                         Actions, Review, Audit, Assistant, Settings
│   ├── src/components/ui.jsx
│   ├── src/lib/api.jsx       API client, auth, formatting
│   └── vercel.json           SPA routing for Vercel
└── render.yaml               Render blueprint for the backend
```

## Run locally

Requirements: Python 3.11+ and Node 18+.

```bash
# Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python init_db.py
python seed_db.py
uvicorn app.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

```bash
# Frontend (second terminal)
cd frontend
npm install
cp .env.example .env        # Windows: copy .env.example .env
npm run dev
# open http://localhost:5173
```

Run the tests with `cd backend && python -m pytest -q` (or `python tests/test_engine.py`).

To start the demo again from scratch: `python seed_db.py --reset`. This deletes all data, including the audit log.

## Demo walkthrough (about 5 minutes)

1. Sign in as the officer. The **Dashboard** shows live KPIs computed from the data.
2. **Regulatory Updates → Upload PDF.** Use `backend/samples/demo_circular_cloud_services.pdf`. The preview shows the extracted text per page and 5 obligations with clause and page references.
3. **Obligation Register.** Open an obligation and read "Why this was extracted" for the rule-by-rule confidence.
4. **Policy Mapping.** See matched policies and controls, missing controls and uncovered requirements. Add or remove a mapping; the finding is recalculated. In the Control register, change a control's status and its linked findings are reassessed.
5. **Compliance Gaps.** Filter by regulator, severity, department and status.
6. **Officer Review.** Approve one finding (its task becomes Open), edit one (the before and after values are recorded), and reject one (a reason is required).
7. **Action Center.** Create a task, reassign it, change its priority, then mark it completed with evidence.
8. **Audit Trail.** Filter by action and export a CSV.
9. **Employee Policy Assistant.** Ask the example questions, then an unrelated question to see the fallback answer.
10. Return to the **Dashboard**. Pending approvals and completed tasks have changed.

## How the rules work

- **Extraction.** Text is segmented by clause numbers (`2.1`, `Clause 4`, `(a)`) while keeping the page number. A sentence becomes an obligation if it contains a trigger such as *shall*, *must*, *required to*, *ensure*, *notify* or *maintain records*. Definitions and very short fragments are skipped.
- **Confidence.** Confidence = base 30 + trigger points + clause found (8) + page retained (2) + responsible entity named (8) + topic keywords (up to 10) + timeline detected (5) − long-sentence penalty.
- **Deadlines.** Patterns such as "within six hours", "not later than 30 days", "at least once a year" and "for a period of 180 days". A deadline of 72 hours or less raises risk to Critical.
- **Mapping score.** Mapping score = topic dictionary expects this target (0.55) + shared terms (up to 0.30) + same department (0.10). The threshold is 0.40.
- **Gap status.** Gap status depends on the state of the mapped controls:
  - All controls Implemented gives Compliant.
  - Any control Partially Implemented or Planned, or a capability missing from the register, gives Partially Compliant.
  - No implemented control gives Non-Compliant.
  
  A control whose SLA is slower than the regulatory timeline (for example a 24-hour incident procedure against a 6-hour requirement) is also flagged.
- **Severity.** Severity starts at the obligation's risk level, rises one level for Non-Compliant, and is Low when compliant.
- **Due dates.** Due date = demo reference date (set in Settings) plus 15, 30, 60 or 90 days for Critical, High, Medium or Low.
- **Review.** Findings are created as **Pending** and are never auto-approved. Draft tasks stay "Awaiting Approval" until the finding is approved. Approved and rejected decisions are final; a later mapping or control change reopens the finding, and the history records "Reopened".
- **Audit.** Database triggers block UPDATE and DELETE on `audit_logs`, and block UPDATE on `officer_reviews`.

## Enabling AI answers in the policy assistant (optional)

1. Sign in at https://aistudio.google.com/apikey with a Google account and click **Create API key**. The free tier needs no card.
2. **Locally:** before starting the backend, set the key in the same terminal:
   - PowerShell: `$env:GEMINI_API_KEY="your-key"`
   - Command Prompt: `set GEMINI_API_KEY=your-key`
   
   Then run `python -m uvicorn app.main:app --reload --port 8000`.
3. **On Render:** open the service, go to **Environment**, add `GEMINI_API_KEY`, and save. Render redeploys.
4. Check `/api/health`. It shows `"ai": {"enabled": true, ...}`, and the assistant page shows "AI-assisted mode is on".

Free-tier notes: requests are rate-limited, so the rule-based fallback may answer during heavy use. On the free tier, Google may use what you send to improve its products. That's fine for this synthetic demo, but don't send real confidential policies on the free tier. Never put the key in code or commit it to GitHub. If `gemini-flash-latest` is unavailable for your key, set `GEMINI_MODEL` to another model listed in AI Studio.

## Deploying online (free tier)

Free hosting wipes local disk on every deploy, so production uses a free **Neon Postgres** database. The app switches from SQLite to Postgres automatically when `DATABASE_URL` is set.

### 1. Database: Neon
1. Sign up at https://neon.tech and create a project (region: Asia Pacific (Singapore) is closest to India).
2. Copy the connection string. It looks like `postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`.

### 2. Code: GitHub
```bash
cd regulaguard
git init
git add .
git commit -m "RegulaGuard hackathon build"
# create an empty repository on github.com, then:
git remote add origin https://github.com/<you>/regulaguard.git
git branch -M main
git push -u origin main
```
`.gitignore` excludes `.env` files and the local database. Check that no secrets are committed before pushing.

### 3. Backend: Render
1. Go to https://render.com, then **New → Blueprint**, and select the repository. Render reads `render.yaml`.
2. When prompted, fill in:
   - `DATABASE_URL`: the Neon connection string
   - `DEMO_PASSWORD`: a password of your choice for the demo accounts
   - `CORS_ORIGINS`: leave blank for now (fill it in after step 4)
   - `SECRET_KEY` is generated automatically.
3. Deploy. On first start the API creates the tables and loads the demo data.
4. Check `https://<service>.onrender.com/api/health`. It should report `"database": "postgres"` and `"documents": 5`.
5. The Swagger docs are at `https://<service>.onrender.com/docs`.

### 4. Frontend: Vercel
1. Go to https://vercel.com, then **Add New → Project**, and import the repository.
2. Set **Root Directory** to `frontend`. Vercel detects Vite automatically (build command `npm run build`, output `dist`).
3. Add the environment variable `VITE_API_URL` = `https://<service>.onrender.com` (no trailing slash).
4. Deploy. You get a URL such as `https://regulaguard.vercel.app`.

### 5. Connect them
In Render, go to **Environment** and set `CORS_ORIGINS` to your exact Vercel URL (for example `https://regulaguard.vercel.app`). Save; Render redeploys. The blueprint also allows Vercel preview URLs that start with `regulaguard` through `CORS_ORIGIN_REGEX`. Adjust it if your project has a different name.

### 6. Verify the live app
Open the Vercel URL on another device, sign in as the officer, and run through the demo walkthrough above. Uploads are processed in memory and stored as text in Postgres, so no file storage is needed.

**Cold starts.** Render's free tier sleeps after about 15 minutes idle, and the first request can take 30–60 seconds. Open the app a minute before presenting.

### Redeploying and updating
- Push to `main`. Render and Vercel both redeploy automatically, and data in Neon is kept.
- Changing `VITE_API_URL` requires a Vercel redeploy, because it is built into the bundle.
- To reset the live demo data, run this locally:
  ```bash
  cd backend
  DATABASE_URL="<neon url>" python seed_db.py --reset
  ```
  On Windows PowerShell, use `$env:DATABASE_URL="<neon url>"; python seed_db.py --reset` instead.

### Troubleshooting
| Symptom | Fix |
|---|---|
| "Cannot reach the RegulaGuard server" | The backend is waking up; wait and retry. Otherwise check `VITE_API_URL`. |
| Browser console shows a CORS error | `CORS_ORIGINS` on Render must exactly match the Vercel URL (https, no trailing slash). |
| Health check shows `sqlite` in production | `DATABASE_URL` is not set on Render. Data would be lost on redeploy. |
| Sign-in fails | Use the `DEMO_PASSWORD` value set on Render. |
| Uploaded PDF gives "No extractable text" | The PDF is a scanned image. Run OCR first. |

## Known limitations

- Rule-based extraction handles clearly worded obligations well. It can miss obligations phrased indirectly, and it can over-extract from long compound sentences. Officer review exists for this reason.
- Scanned PDFs need OCR before upload.
- Authentication is a lightweight signed-token scheme suitable for a demo, not a production identity provider.
