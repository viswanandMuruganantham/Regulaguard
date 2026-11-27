import { useEffect, useState } from "react";
import { api, API_URL, canReview, useApi, useAuth } from "../lib/api.jsx";
import { Badge, Button, Card, DemoNotice, ErrorBox, Field, Loading, PageHeader, Table, useToast } from "../components/ui.jsx";

export default function Settings() {
  const { user } = useAuth();
  const toast = useToast();
  const s = useApi("/api/settings");
  const users = useApi("/api/users");
  const health = useApi("/api/health");
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (s.data) setForm({ reference_date: s.data.reference_date, organisation_name: s.data.organisation_name }); }, [s.data]);

  const save = async () => {
    setBusy(true);
    try { await api("/api/settings", { method: "PUT", body: form }); toast("Settings saved"); s.reload(); }
    catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };

  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Workspace">
          {s.loading && !s.data ? <Loading /> : s.error ? <ErrorBox message={s.error} /> : form && (
            <div className="space-y-4">
              <Field label="Organisation name"><input className="input" value={form.organisation_name} onChange={(e) => setForm({ ...form, organisation_name: e.target.value })} disabled={!canReview(user)} /></Field>
              <Field label="Demo reference date" hint="Due dates for new findings are calculated from this date (Critical +15 days, High +30, Medium +60, Low +90). Dashboard urgency is measured against it.">
                <input type="date" className="input" value={form.reference_date} onChange={(e) => setForm({ ...form, reference_date: e.target.value })} disabled={!canReview(user)} />
              </Field>
              {canReview(user) ? <Button loading={busy} onClick={save}>Save settings</Button> : <p className="text-xs text-slate-500">Only a Compliance Officer or Administrator can change settings.</p>}
            </div>
          )}
        </Card>
        <Card title="System">
          <dl className="space-y-3 text-sm">
            <div><dt className="text-xs text-slate-500">API endpoint</dt><dd className="break-all text-slate-800">{API_URL}</dd></div>
            <div><dt className="text-xs text-slate-500">API documentation</dt><dd><a className="text-brand-700 hover:underline" href={`${API_URL}/docs`} target="_blank" rel="noreferrer">{API_URL}/docs</a></dd></div>
            <div><dt className="text-xs text-slate-500">Database</dt><dd className="text-slate-800">{health.data ? health.data.database : "…"}</dd></div>
            <div><dt className="text-xs text-slate-500">Analysis method</dt><dd className="text-slate-800">Obligation extraction, mapping and gap analysis use deterministic rules: regex trigger phrases, keyword dictionaries, topic-to-control tables and template recommendations.</dd></div>
            <div><dt className="text-xs text-slate-500">Policy assistant</dt><dd className="text-slate-800">{health.data?.ai?.enabled ? `AI-assisted with ${health.data.ai.provider} (${health.data.ai.model}), grounded in the approved handbook, with rule-based fallback.` : "Rule-based policy search. Set GEMINI_API_KEY on the server to enable AI-assisted answers."}</dd></div>
          </dl>
          <DemoNotice className="mt-4" />
        </Card>
        <Card title="Users and roles" className="lg:col-span-2" bodyClass="p-0">
          {users.data ? (
            <Table>
              <thead className="bg-slate-50"><tr><th className="th">Name</th><th className="th">Email</th><th className="th">Role</th><th className="th">Can review findings</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {users.data.map((u) => (
                  <tr key={u.id}><td className="td font-medium">{u.name}{u.id === user.id && <span className="ml-2 text-xs text-slate-400">(you)</span>}</td><td className="td text-slate-600">{u.email}</td><td className="td">{u.role}</td><td className="td"><Badge tone={canReview(u) ? "green" : "slate"}>{canReview(u) ? "Yes" : "No"}</Badge></td></tr>
                ))}
              </tbody>
            </Table>
          ) : <Loading />}
        </Card>
      </div>
    </>
  );
}
