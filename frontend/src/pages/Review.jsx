import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Check, Pencil, X, Lock } from "lucide-react";
import { api, canReview, fmtDate, fmtDateTime, useApi, useAuth } from "../lib/api.jsx";
import { Badge, Button, Card, Confidence, Empty, ErrorBox, Field, Loading, Modal, PageHeader, Select, Tabs, useToast } from "../components/ui.jsx";

function Row({ label, children }) {
  return <div><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-0.5 text-sm text-slate-800">{children}</dd></div>;
}

function EditModal({ f, controls, onClose, onSaved }) {
  const toast = useToast();
  const [v, setV] = useState({
    interpretation: f.interpretation || "", status: f.status, severity: f.severity, recommendation: f.recommendation,
    gap_description: f.gap_description, owner: f.owner, due_date: f.due_date, affected_controls: f.affected_controls, comment: "",
  });
  const [busy, setBusy] = useState(false);
  const toggle = (id) => setV({ ...v, affected_controls: v.affected_controls.includes(id) ? v.affected_controls.filter((x) => x !== id) : [...v.affected_controls, id] });
  const save = async () => {
    setBusy(true);
    try { await api(`/api/findings/${f.id}`, { method: "PUT", body: v }); toast(`${f.id} edited; previous values recorded in the audit trail`); onSaved(); }
    catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };
  return (
    <Modal open wide onClose={onClose} title={`Edit finding ${f.id}`}
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button loading={busy} onClick={save}>Save revision</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Interpretation"><textarea className="input" rows={2} value={v.interpretation} onChange={(e) => setV({ ...v, interpretation: e.target.value })} /></Field></div>
        <Field label="Compliance status"><Select value={v.status} onChange={(x) => setV({ ...v, status: x })} options={["Compliant", "Partially Compliant", "Non-Compliant", "Not Assessed"]} /></Field>
        <Field label="Severity"><Select value={v.severity} onChange={(x) => setV({ ...v, severity: x })} options={["Critical", "High", "Medium", "Low"]} /></Field>
        <div className="sm:col-span-2"><Field label="Gap description"><textarea className="input" rows={3} value={v.gap_description} onChange={(e) => setV({ ...v, gap_description: e.target.value })} /></Field></div>
        <div className="sm:col-span-2"><Field label="Recommended action"><textarea className="input" rows={3} value={v.recommendation} onChange={(e) => setV({ ...v, recommendation: e.target.value })} /></Field></div>
        <Field label="Responsible owner"><input className="input" value={v.owner} onChange={(e) => setV({ ...v, owner: e.target.value })} /></Field>
        <Field label="Due date"><input type="date" className="input" value={v.due_date} onChange={(e) => setV({ ...v, due_date: e.target.value })} /></Field>
        <div className="sm:col-span-2">
          <span className="label">Mapped controls</span>
          <div className="grid max-h-48 gap-1 overflow-y-auto rounded-md border border-slate-200 p-2 sm:grid-cols-2">
            {controls.map((c) => (
              <label key={c.id} className="flex items-center gap-2 rounded px-1.5 py-1 text-sm hover:bg-slate-50">
                <input type="checkbox" checked={v.affected_controls.includes(c.id)} onChange={() => toggle(c.id)} />
                <span className="font-medium">{c.id}</span><span className="truncate text-slate-600">{c.name}</span>
              </label>
            ))}
          </div>
        </div>
        <div className="sm:col-span-2"><Field label="Reviewer note (optional)"><input className="input" value={v.comment} onChange={(e) => setV({ ...v, comment: e.target.value })} /></Field></div>
      </div>
    </Modal>
  );
}

export function FindingDetail({ id, onChanged, compact }) {
  const { user } = useAuth();
  const toast = useToast();
  const { data: f, error, loading, reload } = useApi(id ? `/api/findings/${id}` : null);
  const controls = useApi("/api/controls");
  const [editing, setEditing] = useState(false);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(null);
  const reviewer = canReview(user);

  if (!id) return <Empty title="Select a finding">Choose a finding from the list to review it.</Empty>;
  if (loading && !f) return <Loading />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;
  const o = f.obligation;
  const locked = f.review_status === "Approved" || f.review_status === "Rejected";
  const after = () => { reload(); onChanged?.(); };

  const approve = async () => {
    setBusy("approve");
    try { await api(`/api/findings/${f.id}/approve`, { method: "POST", body: {} }); toast(`${f.id} approved; linked tasks are now active`); after(); }
    catch (e) { toast(e.message, "error"); } finally { setBusy(null); }
  };
  const reject = async () => {
    setBusy("reject");
    try { await api(`/api/findings/${f.id}/reject`, { method: "POST", body: { reason } }); toast(`${f.id} rejected`); setRejecting(false); setReason(""); after(); }
    catch (e) { toast(e.message, "error"); } finally { setBusy(null); }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-xs text-slate-500">{f.id} · version {f.version} · {o.id}</div>
          <h2 className="mt-0.5 text-lg font-semibold text-slate-900">{o.required_action}</h2>
          <div className="mt-2 flex flex-wrap gap-1.5"><Badge>{f.status}</Badge><Badge>{f.severity}</Badge><Badge>{f.review_status}</Badge>{f.was_edited ? <Badge tone="blue">Revised by reviewer</Badge> : null}</div>
        </div>
        {!compact && (
          reviewer ? (
            <div className="flex flex-wrap gap-2">
              <Button variant="success" icon={Check} disabled={locked} loading={busy === "approve"} onClick={approve}>Approve</Button>
              <Button variant="secondary" icon={Pencil} disabled={locked} onClick={() => setEditing(true)}>Edit</Button>
              <Button variant="danger" icon={X} disabled={locked} onClick={() => setRejecting(true)}>Reject</Button>
            </div>
          ) : <div className="flex items-center gap-1.5 text-xs text-slate-500"><Lock className="h-3.5 w-3.5" />Only Compliance Officers can review findings</div>
        )}
      </div>
      {locked && <p className="rounded-md bg-slate-50 px-3 py-2 text-sm text-slate-600">{f.review_status} by {f.reviewed_by} on {fmtDateTime(f.reviewed_at)}.{f.rejection_reason && ` Reason: ${f.rejection_reason}`} Decisions are final; a mapping or control change reopens the finding for a new review.</p>}

      <div>
        <div className="mb-1 text-xs text-slate-500">Exact regulatory clause · {o.regulator} clause {o.clause_no} · {f.document?.title} ({f.document?.reference_no}) · page {o.page_no}</div>
        <blockquote className="rounded-md border-l-4 border-brand-600 bg-slate-50 px-4 py-3 text-sm leading-relaxed text-slate-800">{o.source_text}</blockquote>
        {f.document?.is_demo ? <p className="mt-1 text-xs text-amber-800">Synthetic demo clause – not official regulatory text.</p> : null}
      </div>

      <dl className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Row label="Extracted interpretation">{f.interpretation || o.interpretation}</Row></div>
        <Row label="Mapped policies">{f.affected_policies.length ? f.affected_policies.join(", ") : "None"}</Row>
        <Row label="Mapped controls">
          {o.mappings.filter((m) => m.target_type === "control").length === 0 ? "None" : (
            <span className="flex flex-col gap-1">
              {o.mappings.filter((m) => m.target_type === "control").map((m) => (
                <span key={m.id} className="flex flex-wrap items-center gap-1.5">{m.target_id} {m.target_name} <Badge>{m.control_status}</Badge></span>
              ))}
            </span>
          )}
        </Row>
        {f.missing_controls.length > 0 && <div className="sm:col-span-2"><Row label="Missing controls or capabilities">{f.missing_controls.map((m) => `${m.name} (${m.reason.toLowerCase()})`).join("; ")}</Row></div>}
        <div className="sm:col-span-2"><Row label="Identified gap">{f.gap_description}</Row></div>
        <div className="sm:col-span-2"><Row label="Recommended action">{f.recommendation}</Row></div>
        <Row label="Confidence"><Confidence value={f.confidence} /> <span className="text-xs text-slate-500">(average of extraction confidence and mapping score)</span></Row>
        <Row label="Owner and due date">{f.owner} · {fmtDate(f.due_date)}</Row>
      </dl>

      <div>
        <h3 className="mb-2 text-sm font-semibold text-slate-800">Review history</h3>
        {f.reviews.length === 0 ? <p className="text-sm text-slate-500">No review decisions yet. This finding is not treated as approved.</p> : (
          <ol className="space-y-2">
            {f.reviews.map((r) => (
              <li key={r.id} className="rounded-md border border-slate-200 p-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2"><span><Badge>{r.decision}</Badge> <span className="ml-1 text-slate-700">{r.reviewer_name}</span></span><span className="text-xs text-slate-400">{fmtDateTime(r.created_at)}</span></div>
                {r.reason && <p className="mt-1 text-slate-600">{r.reason}</p>}
                {r.decision === "Edited" && r.before_value && (
                  <div className="mt-2 space-y-1 text-xs">
                    {Object.keys(r.before_value).map((k) => (
                      <div key={k}><span className="font-medium text-slate-600">{k}: </span><span className="text-red-700 line-through">{JSON.stringify(r.before_value[k])}</span> <span className="text-emerald-700">{JSON.stringify(r.after_value?.[k])}</span></div>
                    ))}
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}
      </div>

      {editing && controls.data && <EditModal f={f} controls={controls.data} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); after(); }} />}
      <Modal open={rejecting} onClose={() => setRejecting(false)} title={`Reject ${f.id}`}
        footer={<><Button variant="secondary" onClick={() => setRejecting(false)}>Cancel</Button><Button variant="danger" loading={busy === "reject"} disabled={reason.trim().length < 5} onClick={reject}>Reject finding</Button></>}>
        <Field label="Reason for rejection" hint="Required. Saved with your name and the time, and shown in the audit trail.">
          <textarea className="input" rows={3} value={reason} onChange={(e) => setReason(e.target.value)} autoFocus />
        </Field>
      </Modal>
    </div>
  );
}

export default function Review() {
  const [params, setParams] = useSearchParams();
  const [tab, setTab] = useState("Pending");
  const [selected, setSelected] = useState(params.get("finding"));
  const [sev, setSev] = useState("");
  const { data, error, loading, reload } = useApi("/api/findings");
  const urlFinding = params.get("finding");
  useEffect(() => {
    if (selected && urlFinding !== selected) setParams({ finding: selected }, { replace: true });
    // only react to the user's selection; setParams changes identity on every navigation
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);
  const counts = (s) => data?.filter((f) => f.review_status === s).length ?? 0;
  const rows = (data || []).filter((f) => (tab === "All" || f.review_status === tab) && (!sev || f.severity === sev));

  return (
    <>
      <PageHeader title="Officer review" description="Every automatically generated finding stays pending until a Compliance Officer approves, edits or rejects it. Decisions are recorded with reviewer identity and time." />
      <Tabs value={tab} onChange={setTab} tabs={[
        { value: "Pending", label: "Pending", count: counts("Pending") }, { value: "Edited", label: "Edited", count: counts("Edited") },
        { value: "Approved", label: "Approved", count: counts("Approved") }, { value: "Rejected", label: "Rejected", count: counts("Rejected") },
        { value: "All", label: "All", count: data?.length },
      ]} />
      {loading && !data ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : (
        <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
          <Card bodyClass="p-0">
            <div className="border-b border-slate-100 p-3"><Select value={sev} onChange={setSev} placeholder="All severities" options={["Critical", "High", "Medium", "Low"]} /></div>
            {rows.length === 0 ? <Empty title={`No ${tab.toLowerCase()} findings`} /> : (
              <ul className="max-h-[70vh] divide-y divide-slate-100 overflow-y-auto">
                {rows.map((f) => (
                  <li key={f.id}>
                    <button onClick={() => setSelected(f.id)} className={`w-full px-4 py-3 text-left hover:bg-slate-50 ${selected === f.id ? "bg-brand-50" : ""}`}>
                      <div className="flex items-center justify-between gap-2 text-xs text-slate-500"><span>{f.id} · {f.regulator} cl. {f.clause_no}</span><Badge>{f.severity}</Badge></div>
                      <div className="mt-1 line-clamp-2 text-sm text-slate-800">{f.required_action}</div>
                      <div className="mt-1.5 flex gap-1.5"><Badge>{f.status}</Badge>{tab === "All" && <Badge>{f.review_status}</Badge>}</div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card><FindingDetail key={selected || "none"} id={selected} onChanged={reload} /></Card>
        </div>
      )}
    </>
  );
}
