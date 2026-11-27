import { useEffect, useRef, useState } from "react";
import { Send, BookOpen, Sparkles } from "lucide-react";
import { api, useApi } from "../lib/api.jsx";
import { Button, Card, PageHeader } from "../components/ui.jsx";

const EXAMPLES = [
  "Which policies are available?",
  "Can we store customer personal data in an external application?",
  "How long should customer data be retained?",
  "What should an employee do after discovering a data breach?",
  "I clicked a phishing link, what should I do?",
  "Do administrators need multi-factor authentication?",
  "What is KYC and why does it matter for banks?",
  "Explain the DPDP Act in simple terms",
];

const SOURCE = {
  policy: { label: "From approved policy", cls: "bg-emerald-50 text-emerald-700 ring-emerald-600/20" },
  general: { label: "General guidance – not company policy", cls: "bg-amber-50 text-amber-800 ring-amber-600/25" },
  refuse: { label: "Declined", cls: "bg-slate-100 text-slate-600 ring-slate-500/20" },
  none: { label: "No matching policy", cls: "bg-slate-100 text-slate-600 ring-slate-500/20" },
};

function Answer({ m }) {
  const src = SOURCE[m.source] || SOURCE.none;
  const box = m.error ? "border-red-200 bg-red-50 text-red-800"
    : m.source === "policy" ? "border-slate-200 bg-white text-slate-800"
    : "border-amber-200 bg-amber-50/60 text-slate-800";
  return (
    <div className="max-w-[90%]">
      {!m.error && (
        <div className="mb-1 flex flex-wrap items-center gap-1.5">
          <span className={`rounded px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${src.cls}`}>{src.label}</span>
          <span className="text-xs text-slate-400">{m.engine?.startsWith("gemini") ? "AI-assisted (Google Gemini)" : "Policy search"}</span>
        </div>
      )}
      <div className={`rounded-lg border px-4 py-3 text-sm leading-relaxed ${box}`}>
        {m.answer.split(/\n{2,}/).map((p, j) => <p key={j} className={`whitespace-pre-line ${j ? "mt-3" : ""}`}>{p}</p>)}
      </div>
      {m.citations?.length > 0 && (
        <div className="mt-1.5 flex flex-wrap gap-1.5">
          {m.citations.map((c) => (
            <span key={c.policy_id + c.section} className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
              {c.policy_id} §{c.section} {c.section_title}
            </span>
          ))}
        </div>
      )}
      {m.notice && <p className="mt-1.5 text-xs text-amber-800">{m.notice}</p>}
    </div>
  );
}

export default function Assistant() {
  const health = useApi("/api/health");
  const ai = health.data?.ai?.enabled;
  const [q, setQ] = useState("");
  const [items, setItems] = useState([]);
  const [busy, setBusy] = useState(false);
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [items, busy]);

  const ask = async (question) => {
    const text = (question ?? q).trim();
    if (text.length < 2 || busy) return;
    const history = items.filter((m) => !m.error).slice(-6).map((m) => ({ role: m.role, text: m.role === "user" ? m.text : m.answer }));
    setBusy(true); setQ("");
    setItems((x) => [...x, { role: "user", text }]);
    try {
      const r = await api("/api/assistant/ask", { method: "POST", body: { question: text, history } });
      setItems((x) => [...x, { role: "bot", ...r }]);
    } catch (e) {
      setItems((x) => [...x, { role: "bot", answered: false, answer: e.message, citations: [], error: true }]);
    } finally { setBusy(false); }
  };

  return (
    <>
      <PageHeader title="Employee policy assistant"
        description={ai
          ? "Answers come from the approved policy handbook first, with policy and section citations. Questions the handbook does not cover get general guidance that is clearly labelled as not company policy."
          : "Answers come only from sections of the approved internal policy handbook, quoted with policy ID and section number. Questions outside the handbook are referred to Compliance."} />
      <div className="grid gap-5 lg:grid-cols-[1fr_300px]">
        <Card bodyClass="flex h-[68vh] flex-col p-0">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {items.length === 0 && (
              <div className="py-10 text-center text-sm text-slate-500">
                <BookOpen className="mx-auto mb-2 h-6 w-6 text-slate-400" />
                {ai ? "Ask anything about company policy, compliance or regulations." : "Ask a question about company policy, or pick an example."}
              </div>
            )}
            {items.map((m, i) => m.role === "user" ? (
              <div key={i} className="flex justify-end"><div className="max-w-[80%] whitespace-pre-line rounded-lg bg-brand-600 px-4 py-2.5 text-sm text-white">{m.text}</div></div>
            ) : <Answer key={i} m={m} />)}
            {busy && <p className="text-sm text-slate-500">{ai ? "Checking the policy handbook and preparing an answer…" : "Searching the policy handbook…"}</p>}
            <div ref={end} />
          </div>
          <form className="flex gap-2 border-t border-slate-100 p-3" onSubmit={(e) => { e.preventDefault(); ask(); }}>
            <input className="input" value={q} maxLength={1000} onChange={(e) => setQ(e.target.value)} placeholder="Ask a question…" aria-label="Question" />
            <Button type="submit" icon={Send} loading={busy} disabled={q.trim().length < 2}>Ask</Button>
          </form>
        </Card>
        <div className="space-y-4">
          <Card title="Example questions" bodyClass="p-2">
            {EXAMPLES.map((e) => (
              <button key={e} onClick={() => ask(e)} disabled={busy} className="block w-full rounded px-3 py-2 text-left text-sm text-slate-700 hover:bg-slate-50">{e}</button>
            ))}
          </Card>
          <Card title="How answers are found">
            {ai ? (
              <div className="space-y-2 text-xs leading-relaxed text-slate-600">
                <p className="flex items-center gap-1.5 font-medium text-slate-700"><Sparkles className="h-3.5 w-3.5" />AI-assisted mode is on</p>
                <p>Each question is sent to Google Gemini together with the approved handbook. The model must cite a policy section for anything it presents as company policy.</p>
                <p>RegulaGuard checks every citation against the real handbook. Invented policies or sections are removed, and the answer is relabelled as general guidance.</p>
                <p>If the AI service is unavailable or the free quota runs out, the rule-based policy search answers instead.</p>
              </div>
            ) : (
              <p className="text-xs leading-relaxed text-slate-600">The question is classified by keyword (retention, breach, access, third parties, privacy, continuity, training, testing, logging, disposal, governance), then approved policy sections are scored by shared terms and topic tags. The best-scoring sections are quoted with their citation. If no section scores above the threshold, the assistant does not answer.</p>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
