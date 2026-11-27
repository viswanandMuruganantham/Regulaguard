import { useEffect, useState } from "react";
import { Download, Search, Lock } from "lucide-react";
import { fmtDateTime, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageHeader, Select, Table } from "../components/ui.jsx";

const ACTIONS = ["Document uploaded", "Document processed", "Obligation extracted", "Obligation edited", "Policy mapped", "Mapping changed",
  "Gap identified", "Gap reassessed", "Finding edited", "Finding approved", "Finding rejected", "Task created", "Task assigned",
  "Task updated", "Task completed", "Policy edited", "Control updated", "Settings changed", "Policy question asked", "User signed in", "Workspace initialised"];
const TONE = { "Finding approved": "green", "Task completed": "green", "Finding rejected": "red", "Finding edited": "blue", "Gap identified": "amber", "Gap reassessed": "amber" };

function Value({ v }) {
  if (v == null || v === "") return <span className="text-slate-300">—</span>;
  let text = v;
  try { text = JSON.stringify(JSON.parse(v), null, 1); } catch { /* plain string */ }
  return <pre className="max-h-24 max-w-[240px] overflow-auto whitespace-pre-wrap break-words font-sans text-xs text-slate-600">{text}</pre>;
}

export default function Audit() {
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  const [action, setAction] = useState("");
  const [userName, setUserName] = useState("");
  useEffect(() => { const t = setTimeout(() => setDq(q), 300); return () => clearTimeout(t); }, [q]);
  const params = new URLSearchParams({ limit: "1000", ...(dq && { q: dq }), ...(action && { action }), ...(userName && { user_name: userName }) });
  const { data, error, loading, reload } = useApi(`/api/audit?${params}`);
  const users = useApi("/api/users");

  const exportCsv = () => {
    const cols = ["id", "ts", "user_name", "action", "record_id", "previous_value", "new_value", "description"];
    const esc = (s) => `"${String(s ?? "").replace(/"/g, '""')}"`;
    const csv = [cols.join(","), ...(data || []).map((r) => cols.map((c) => esc(r[c])).join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    const a = document.createElement("a"); a.href = url; a.download = "regulaguard-audit-trail.csv"; a.click(); URL.revokeObjectURL(url);
  };

  return (
    <>
      <PageHeader title="Audit trail" description="Append-only event log. The database rejects any update or deletion of audit and review records, so earlier decisions cannot be silently overwritten."
        actions={<Button variant="secondary" icon={Download} onClick={exportCsv} disabled={!data?.length}>Export CSV</Button>} />
      <Card bodyClass="p-0">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input className="input pl-9" placeholder="Search description, record or event ID" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <Select className="w-52" value={action} onChange={setAction} placeholder="All actions" options={ACTIONS} />
          <Select className="w-48" value={userName} onChange={setUserName} placeholder="All users"
            options={[...(users.data || []).map((u) => u.name), "System (demo seed)"]} />
          <span className="flex items-center gap-1 text-xs text-slate-500"><Lock className="h-3.5 w-3.5" />{data?.length ?? 0} events</span>
        </div>
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : data.length === 0 ? <Empty title="No events match these filters" /> : (
          <Table>
            <thead className="bg-slate-50"><tr><th className="th">Event</th><th className="th">Time</th><th className="th">User</th><th className="th">Action</th><th className="th">Record</th><th className="th">Previous value</th><th className="th">New value</th><th className="th">Description</th></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {data.map((e) => (
                <tr key={e.id}>
                  <td className="td whitespace-nowrap text-xs text-slate-500">{e.id}</td>
                  <td className="td whitespace-nowrap text-xs text-slate-600">{fmtDateTime(e.ts)}</td>
                  <td className="td whitespace-nowrap text-slate-700">{e.user_name}</td>
                  <td className="td"><Badge tone={TONE[e.action] || "slate"}>{e.action}</Badge></td>
                  <td className="td whitespace-nowrap text-xs font-medium text-slate-700">{e.record_id || "—"}</td>
                  <td className="td"><Value v={e.previous_value} /></td>
                  <td className="td"><Value v={e.new_value} /></td>
                  <td className="td max-w-sm text-xs text-slate-600">{e.description}</td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
    </>
  );
}
