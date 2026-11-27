import { useState } from "react";
import { Plus, Trash2, Pencil, AlertTriangle } from "lucide-react";
import { api, fmtDate, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, ErrorBox, Field, Loading, Modal, PageHeader, Select, Table, Tabs, useToast } from "../components/ui.jsx";

function MappingRow({ o, policies, controls, onChanged }) {
  const toast = useToast();
  const [adding, setAdding] = useState("");
  const [busy, setBusy] = useState(false);
  const add = async () => {
    if (!adding) return;
    const [type, id] = adding.split(":");
    setBusy(true);
    try {
      await api("/api/mappings", { method: "POST", body: { obligation_id: o.id, target_type: type, target_id: id } });
      toast(`${id} mapped to ${o.id}; finding recalculated`);
      setAdding(""); onChanged();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  const remove = async (m) => {
    setBusy(true);
    try {
      await api(`/api/mappings/${m.mapping_id}`, { method: "DELETE" });
      toast(`${m.id} unmapped from ${o.id}; finding recalculated`); onChanged();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  const mapped = new Set([...o.policies, ...o.controls].map((x) => x.id));
  const chip = (m, kind) => (
    <span key={m.id} className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs">
      <span className="font-medium text-slate-800">{m.id}</span>
      <span className="text-slate-600">{m.name}</span>
      {kind === "control" && m.status && <Badge>{m.status}</Badge>}
      <span className="text-slate-400">{m.method === "manual" ? "manual" : m.score?.toFixed(2)}</span>
      <button disabled={busy} onClick={() => remove(m)} className="text-slate-400 hover:text-red-600" aria-label={`Remove ${m.id}`}><Trash2 className="h-3.5 w-3.5" /></button>
    </span>
  );
  return (
    <tr className="align-top">
      <td className="td whitespace-nowrap"><div className="font-medium text-slate-800">{o.id}</div><div className="text-xs text-slate-400">{o.regulator} cl. {o.clause_no}</div></td>
      <td className="td max-w-xs text-slate-700">{o.required_action}</td>
      <td className="td"><div className="flex flex-wrap gap-1.5">{o.policies.map((m) => chip(m, "policy"))}{o.policies.length === 0 && <span className="text-xs text-red-700">No policy</span>}</div></td>
      <td className="td">
        <div className="flex flex-wrap gap-1.5">{o.controls.map((m) => chip(m, "control"))}</div>
        {o.uncovered && <div className="mt-1 flex items-center gap-1 text-xs text-red-700"><AlertTriangle className="h-3.5 w-3.5" />Uncovered requirement: no control mapped</div>}
        {o.missing.length > 0 && <div className="mt-1 text-xs text-amber-800">Missing: {o.missing.map((m) => m.name).join(", ")}</div>}
      </td>
      <td className="td text-right tabular-nums">{o.mapping_confidence}%</td>
      <td className="td">
        <div className="flex gap-1.5">
          <select className="input w-40 py-1.5 text-xs" value={adding} onChange={(e) => setAdding(e.target.value)} aria-label="Add mapping">
            <option value="">Add mapping…</option>
            <optgroup label="Policies">{policies.filter((p) => !mapped.has(p.id)).map((p) => <option key={p.id} value={`policy:${p.id}`}>{p.id} {p.name}</option>)}</optgroup>
            <optgroup label="Controls">{controls.filter((c) => !mapped.has(c.id)).map((c) => <option key={c.id} value={`control:${c.id}`}>{c.id} {c.name}</option>)}</optgroup>
          </select>
          <Button size="sm" icon={Plus} disabled={!adding} loading={busy} onClick={add} aria-label="Add" />
        </div>
      </td>
    </tr>
  );
}

function MappingTab({ policies, controls }) {
  const { data, error, loading, reload } = useApi("/api/mappings");
  const [reg, setReg] = useState("");
  const [onlyGaps, setOnlyGaps] = useState(false);
  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;
  const rows = data.filter((o) => (!reg || o.regulator === reg) && (!onlyGaps || o.uncovered || o.missing.length));
  return (
    <Card bodyClass="p-0">
      <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 p-4">
        <Select className="w-40" value={reg} onChange={setReg} placeholder="All regulators" options={["RBI", "SEBI", "IRDAI", "DPDP", "Other"]} />
        <label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" checked={onlyGaps} onChange={(e) => setOnlyGaps(e.target.checked)} />Only obligations with missing or uncovered controls</label>
        <span className="text-xs text-slate-500">Scores: topic dictionary (+0.55), shared terms (up to +0.30), same department (+0.10). Changing a mapping recalculates the finding and returns it to review.</span>
      </div>
      <Table>
        <thead className="bg-slate-50"><tr><th className="th">Obligation</th><th className="th">Requirement</th><th className="th">Matched policies</th><th className="th">Matched controls</th><th className="th text-right">Confidence</th><th className="th">Change</th></tr></thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((o) => <MappingRow key={o.id} o={o} policies={policies} controls={controls} onChanged={reload} />)}
        </tbody>
      </Table>
    </Card>
  );
}

function PolicyEditor({ policy, onClose, onSaved }) {
  const toast = useToast();
  const [p, setP] = useState(policy);
  const [busy, setBusy] = useState(false);
  const setSec = (i, k, v) => setP({ ...p, sections: p.sections.map((s, j) => (j === i ? { ...s, [k]: v } : s)) });
  const save = async () => {
    setBusy(true);
    try {
      await api(`/api/policies/${p.id}`, { method: "PUT", body: { name: p.name, description: p.description, version: p.version, last_reviewed: p.last_reviewed, department: p.department, sections: p.sections } });
      toast(`${p.name} saved`); onSaved();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Modal open onClose={onClose} wide title={`Edit ${policy.id} – ${policy.name}`}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>Save policy</Button></>}>
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="sm:col-span-2"><Field label="Policy name"><input className="input" value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} /></Field></div>
          <Field label="Version"><input className="input" value={p.version} onChange={(e) => setP({ ...p, version: e.target.value })} /></Field>
          <Field label="Last reviewed"><input type="date" className="input" value={p.last_reviewed} onChange={(e) => setP({ ...p, last_reviewed: e.target.value })} /></Field>
          <div className="sm:col-span-4"><Field label="Description"><textarea className="input" rows={2} value={p.description} onChange={(e) => setP({ ...p, description: e.target.value })} /></Field></div>
        </div>
        {p.sections.map((s, i) => (
          <div key={i} className="rounded-md border border-slate-200 p-3">
            <div className="grid gap-3 sm:grid-cols-6">
              <Field label="Section"><input className="input" value={s.no} onChange={(e) => setSec(i, "no", e.target.value)} /></Field>
              <div className="sm:col-span-4"><Field label="Title"><input className="input" value={s.title} onChange={(e) => setSec(i, "title", e.target.value)} /></Field></div>
              <div className="flex items-end"><Button variant="ghost" size="sm" icon={Trash2} onClick={() => setP({ ...p, sections: p.sections.filter((_, j) => j !== i) })}>Remove</Button></div>
              <div className="sm:col-span-6"><Field label="Text"><textarea className="input" rows={3} value={s.text} onChange={(e) => setSec(i, "text", e.target.value)} /></Field></div>
            </div>
          </div>
        ))}
        <Button variant="secondary" icon={Plus} onClick={() => setP({ ...p, sections: [...p.sections, { no: "", title: "", text: "", tags: [] }] })}>Add section</Button>
      </div>
    </Modal>
  );
}

function PoliciesTab({ policies, reload }) {
  const [view, setView] = useState(null);
  const [edit, setEdit] = useState(null);
  return (
    <>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {policies.map((p) => (
          <Card key={p.id} className="flex flex-col" bodyClass="flex flex-1 flex-col p-4">
            <div className="text-xs text-slate-400">{p.id} · v{p.version}</div>
            <h3 className="mt-0.5 text-sm font-semibold text-slate-900">{p.name}</h3>
            <p className="mt-1 flex-1 text-sm text-slate-600">{p.description}</p>
            <div className="mt-3 text-xs text-slate-500">{p.department} · reviewed {fmtDate(p.last_reviewed)}</div>
            <div className="mt-1 text-xs text-slate-500">Controls: {p.control_refs.join(", ") || "—"}</div>
            <div className="mt-3 flex gap-2">
              <Button size="sm" variant="secondary" onClick={() => setView(p)}>View sections</Button>
              <Button size="sm" variant="ghost" icon={Pencil} onClick={() => setEdit(p)}>Edit</Button>
            </div>
          </Card>
        ))}
      </div>
      {view && (
        <Modal open onClose={() => setView(null)} wide title={`${view.id} – ${view.name}`}>
          <p className="mb-4 text-sm text-slate-600">{view.description}</p>
          <div className="space-y-4">
            {view.sections.map((s) => (
              <div key={s.no}><h4 className="text-sm font-semibold text-slate-800">{s.no} {s.title}</h4><p className="mt-1 text-sm leading-relaxed text-slate-700">{s.text}</p></div>
            ))}
          </div>
        </Modal>
      )}
      {edit && <PolicyEditor policy={edit} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); reload(); }} />}
    </>
  );
}

function ControlsTab({ controls, reload }) {
  const toast = useToast();
  const [edit, setEdit] = useState(null);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try {
      const { id, status, coverage_note, owner, evidence_ref, last_reviewed } = edit;
      const r = await api(`/api/controls/${id}`, { method: "PUT", body: { status, coverage_note, owner, evidence_ref, last_reviewed } });
      const n = r.reassessed?.length || 0;
      toast(n ? `${id} updated; ${n} linked findings reassessed and returned to review` : `${id} updated`); setEdit(null); reload();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Card bodyClass="p-0">
      <Table>
        <thead className="bg-slate-50"><tr><th className="th">Control</th><th className="th">Owner</th><th className="th">Status</th><th className="th">Coverage note</th><th className="th">Reviewed</th><th className="th">Evidence</th><th className="th" /></tr></thead>
        <tbody className="divide-y divide-slate-100">
          {controls.map((c) => (
            <tr key={c.id}>
              <td className="td"><div className="font-medium text-slate-800">{c.id} {c.name}</div><div className="max-w-sm text-xs text-slate-500">{c.description}</div></td>
              <td className="td text-slate-600">{c.owner}<div className="text-xs text-slate-400">{c.department}</div></td>
              <td className="td"><Badge>{c.status}</Badge></td>
              <td className="td max-w-xs text-xs text-slate-600">{c.coverage_note || "—"}</td>
              <td className="td whitespace-nowrap text-slate-600">{fmtDate(c.last_reviewed)}</td>
              <td className="td whitespace-nowrap text-xs text-slate-600">{c.evidence_ref || "—"}</td>
              <td className="td"><Button size="sm" variant="ghost" icon={Pencil} onClick={() => setEdit({ ...c })}>Edit</Button></td>
            </tr>
          ))}
        </tbody>
      </Table>
      {edit && (
        <Modal open onClose={() => setEdit(null)} title={`Edit ${edit.id} ${edit.name}`}
          footer={<><Button variant="secondary" onClick={() => setEdit(null)}>Cancel</Button><Button loading={busy} onClick={save}>Save control</Button></>}>
          <div className="space-y-4">
            <Field label="Implementation status"><Select value={edit.status} onChange={(v) => setEdit({ ...edit, status: v })} options={["Implemented", "Partially Implemented", "Planned", "Not Implemented"]} /></Field>
            <Field label="Coverage note"><textarea className="input" rows={2} value={edit.coverage_note || ""} onChange={(e) => setEdit({ ...edit, coverage_note: e.target.value })} /></Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Owner"><input className="input" value={edit.owner} onChange={(e) => setEdit({ ...edit, owner: e.target.value })} /></Field>
              <Field label="Last reviewed"><input type="date" className="input" value={edit.last_reviewed || ""} onChange={(e) => setEdit({ ...edit, last_reviewed: e.target.value })} /></Field>
            </div>
            <Field label="Evidence reference"><input className="input" value={edit.evidence_ref || ""} onChange={(e) => setEdit({ ...edit, evidence_ref: e.target.value })} /></Field>
          </div>
        </Modal>
      )}
    </Card>
  );
}

export default function Mapping() {
  const [tab, setTab] = useState("mapping");
  const pol = useApi("/api/policies");
  const ctl = useApi("/api/controls");
  return (
    <>
      <PageHeader title="Policy and control mapping" description="How each regulatory obligation is covered by the internal policy handbook and control register. Officers can override any automatic mapping." />
      <Tabs value={tab} onChange={setTab} tabs={[
        { value: "mapping", label: "Obligation mapping" },
        { value: "policies", label: "Policy handbook", count: pol.data?.length },
        { value: "controls", label: "Control register", count: ctl.data?.length },
      ]} />
      {(pol.loading && !pol.data) || (ctl.loading && !ctl.data) ? <Loading /> : pol.error || ctl.error ? <ErrorBox message={pol.error || ctl.error} /> : (
        <>
          {tab === "mapping" && <MappingTab policies={pol.data} controls={ctl.data} />}
          {tab === "policies" && <PoliciesTab policies={pol.data} reload={pol.reload} />}
          {tab === "controls" && <ControlsTab controls={ctl.data} reload={ctl.reload} />}
        </>
      )}
    </>
  );
}
