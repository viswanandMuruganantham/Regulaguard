import { useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Pencil, CheckCircle2 } from "lucide-react";
import { api, fmtDate, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, Empty, ErrorBox, Field, Loading, Modal, PageHeader, Progress, Select, Table, useToast } from "../components/ui.jsx";

const STATUSES = ["Awaiting Approval", "Open", "In Progress", "Blocked", "Completed", "Cancelled"];
const PRIORITIES = ["Critical", "High", "Medium", "Low"];

function TaskForm({ task, findings, onClose, onSaved }) {
  const toast = useToast();
  const isNew = !task.id;
  const [v, setV] = useState(task);
  const [busy, setBusy] = useState(false);
  const set = (k) => (x) => setV({ ...v, [k]: x });
  const locked = v.status === "Awaiting Approval" && !isNew;
  const save = async () => {
    setBusy(true);
    try {
      if (isNew) {
        await api("/api/actions", { method: "POST", body: { title: v.title, description: v.description, owner: v.owner, department: v.department, priority: v.priority, due_date: v.due_date || null, finding_id: v.finding_id || null } });
        toast("Task created");
      } else {
        const body = { title: v.title, description: v.description, owner: v.owner, department: v.department, priority: v.priority, due_date: v.due_date, progress: Number(v.progress), evidence: v.evidence };
        if (v.status !== task.status) body.status = v.status;
        await api(`/api/actions/${v.id}`, { method: "PUT", body });
        toast(`${v.id} saved`);
      }
      onSaved();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Modal open onClose={onClose} wide title={isNew ? "Create task" : `Edit ${task.id}`}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>{isNew ? "Create task" : "Save task"}</Button></>}>
      {locked && <p className="mb-4 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900">This task was generated from finding {task.finding_id} and activates when the finding is approved in Officer Review. You can adjust details now.</p>}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Task title"><input className="input" value={v.title} onChange={(e) => set("title")(e.target.value)} /></Field></div>
        <div className="sm:col-span-2"><Field label="Description"><textarea className="input" rows={3} value={v.description || ""} onChange={(e) => set("description")(e.target.value)} /></Field></div>
        {isNew && <div className="sm:col-span-2"><Field label="Linked finding (optional)"><Select value={v.finding_id} onChange={set("finding_id")} placeholder="None" options={findings.map((f) => ({ value: f.id, label: `${f.id} – ${f.regulator} cl. ${f.clause_no} – ${f.required_action.slice(0, 70)}` }))} /></Field></div>}
        <Field label="Responsible owner"><input className="input" value={v.owner || ""} onChange={(e) => set("owner")(e.target.value)} /></Field>
        <Field label="Department"><input className="input" value={v.department || ""} onChange={(e) => set("department")(e.target.value)} /></Field>
        <Field label="Priority"><Select value={v.priority} onChange={set("priority")} options={PRIORITIES} /></Field>
        <Field label="Due date"><input type="date" className="input" value={v.due_date || ""} onChange={(e) => set("due_date")(e.target.value)} /></Field>
        {!isNew && <>
          <Field label="Status"><Select value={v.status} onChange={set("status")} options={locked ? ["Awaiting Approval"] : STATUSES.filter((s) => s !== "Awaiting Approval")} /></Field>
          <Field label={`Progress: ${v.progress}%`}><input type="range" min="0" max="100" step="5" value={v.progress} disabled={locked} onChange={(e) => set("progress")(e.target.value)} className="w-full" /></Field>
          <div className="sm:col-span-2"><Field label="Completion evidence" hint="Required before a task can be marked completed."><textarea className="input" rows={2} value={v.evidence || ""} onChange={(e) => set("evidence")(e.target.value)} placeholder="e.g. Change ticket, test report reference, screenshot location" /></Field></div>
        </>}
      </div>
    </Modal>
  );
}

function CompleteModal({ task, onClose, onSaved }) {
  const toast = useToast();
  const [evidence, setEvidence] = useState(task.evidence || "");
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try { await api(`/api/actions/${task.id}`, { method: "PUT", body: { status: "Completed", evidence } }); toast(`${task.id} marked completed`); onSaved(); }
    catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Modal open onClose={onClose} title={`Complete ${task.id}`}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button variant="success" loading={busy} disabled={!evidence.trim()} onClick={save}>Mark completed</Button></>}>
      <p className="mb-3 text-sm text-slate-700">{task.title}</p>
      <Field label="Completion evidence"><textarea className="input" rows={3} value={evidence} onChange={(e) => setEvidence(e.target.value)} autoFocus /></Field>
    </Modal>
  );
}

export default function Actions() {
  const { data, error, loading, reload } = useApi("/api/actions");
  const findings = useApi("/api/findings");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [edit, setEdit] = useState(null);
  const [complete, setComplete] = useState(null);
  const rows = (data || []).filter((a) => (!status || a.status === status) && (!priority || a.priority === priority));
  const active = (data || []).filter((a) => a.status !== "Cancelled");
  const done = active.filter((a) => a.status === "Completed").length;
  const pct = active.length ? Math.round((100 * done) / active.length) : 0;
  const blank = { title: "", description: "", owner: "", department: "", priority: "Medium", due_date: "", finding_id: "" };

  return (
    <>
      <PageHeader title="Action center" description="Remediation tasks generated from compliance gaps. Tasks from automatic findings activate only after officer approval."
        actions={<Button icon={Plus} onClick={() => setEdit(blank)}>Create task</Button>} />
      <div className="mb-5 grid gap-3 sm:grid-cols-4">
        {["Awaiting Approval", "Open", "In Progress", "Completed"].map((s) => (
          <button key={s} onClick={() => setStatus(status === s ? "" : s)} className={`rounded-lg border bg-white p-4 text-left shadow-card ${status === s ? "border-brand-600" : "border-slate-200"}`}>
            <div className="text-xs text-slate-500">{s}</div>
            <div className="mt-1 text-2xl font-semibold tabular-nums">{(data || []).filter((a) => a.status === s).length}</div>
          </button>
        ))}
      </div>
      <Card className="mb-5">
        <div className="flex items-center justify-between text-sm"><span className="font-medium text-slate-700">Overall remediation progress</span><span className="tabular-nums text-slate-600">{done} of {active.length} tasks completed</span></div>
        <div className="mt-2 h-2 rounded-full bg-slate-200"><div className="h-2 rounded-full bg-emerald-600" style={{ width: `${pct}%` }} /></div>
      </Card>
      <Card bodyClass="p-0">
        <div className="flex flex-wrap gap-3 border-b border-slate-100 p-4">
          <Select className="w-48" value={status} onChange={setStatus} placeholder="All statuses" options={STATUSES} />
          <Select className="w-40" value={priority} onChange={setPriority} placeholder="All priorities" options={PRIORITIES} />
        </div>
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : rows.length === 0 ? <Empty title="No tasks match these filters" /> : (
          <Table>
            <thead className="bg-slate-50"><tr><th className="th">Task</th><th className="th">Source</th><th className="th">Owner</th><th className="th">Priority</th><th className="th">Due</th><th className="th">Status</th><th className="th">Progress</th><th className="th" /></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((a) => (
                <tr key={a.id}>
                  <td className="td max-w-sm"><div className="font-medium text-slate-800">{a.title}</div><div className="text-xs text-slate-500">{a.id} · {a.description}</div>{a.evidence && <div className="mt-1 text-xs text-emerald-800">Evidence: {a.evidence}</div>}</td>
                  <td className="td whitespace-nowrap text-xs">{a.finding_id ? <Link className="text-brand-700 hover:underline" to={`/review?finding=${a.finding_id}`}>{a.finding_id}</Link> : "Manual"}<div className="text-slate-400">{a.obligation_id}{a.clause_no ? ` · cl. ${a.clause_no}` : ""}</div></td>
                  <td className="td text-slate-600">{a.owner}<div className="text-xs text-slate-400">{a.department}</div></td>
                  <td className="td"><Badge>{a.priority}</Badge></td>
                  <td className="td whitespace-nowrap text-slate-600">{fmtDate(a.due_date)}</td>
                  <td className="td"><Badge>{a.status}</Badge></td>
                  <td className="td"><Progress value={a.progress} /></td>
                  <td className="td whitespace-nowrap">
                    <div className="flex gap-1">
                      <Button size="sm" variant="ghost" icon={Pencil} onClick={() => setEdit({ ...a })}>Edit</Button>
                      {!["Completed", "Cancelled", "Awaiting Approval"].includes(a.status) && <Button size="sm" variant="ghost" icon={CheckCircle2} onClick={() => setComplete(a)}>Complete</Button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
      {edit && <TaskForm task={edit} findings={findings.data || []} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); reload(); }} />}
      {complete && <CompleteModal task={complete} onClose={() => setComplete(null)} onSaved={() => { setComplete(null); reload(); }} />}
    </>
  );
}
