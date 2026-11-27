import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, Pencil } from "lucide-react";
import { api, fmtDate, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, Confidence, DemoNotice, Empty, ErrorBox, Field, Loading, Modal, PageHeader, Select, Table, useToast } from "../components/ui.jsx";

export function ObligationDetail({ id, onClose, onChanged }) {
  const toast = useToast();
  const { data, error, loading, reload } = useApi(id ? `/api/obligations/${id}` : null);
  const [edit, setEdit] = useState(null);
  const [busy, setBusy] = useState(false);

  const save = async () => {
    setBusy(true);
    try {
      await api(`/api/obligations/${id}`, { method: "PUT", body: edit });
      toast("Obligation updated");
      setEdit(null); reload(); onChanged?.();
    } catch (e) { toast(e.message, "error"); } finally { setBusy(false); }
  };

  return (
    <Modal open={!!id} onClose={onClose} wide title={data ? `${data.id} · ${data.regulator} clause ${data.clause_no}` : "Obligation"}
      footer={data && (edit
        ? <><Button variant="secondary" onClick={() => setEdit(null)}>Cancel</Button><Button loading={busy} onClick={save}>Save changes</Button></>
        : <Button variant="secondary" icon={Pencil} onClick={() => setEdit({ interpretation: data.interpretation, required_action: data.required_action, department: data.department, owner: data.owner, deadline: data.deadline, risk_level: data.risk_level })}>Edit details</Button>)}>
      {loading && <Loading />}
      {error && <ErrorBox message={error} />}
      {data && (
        <div className="space-y-5">
          <div>
            <div className="mb-1 text-xs text-slate-500">Exact source text · {data.regulation_title} · page {data.page_no}{data.is_demo ? " · synthetic demo clause" : ""}</div>
            <blockquote className="rounded-md border-l-4 border-brand-600 bg-slate-50 px-4 py-3 text-sm leading-relaxed text-slate-800">{data.source_text}</blockquote>
          </div>
          {edit ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2"><Field label="Plain-language interpretation"><textarea className="input" rows={3} value={edit.interpretation} onChange={(e) => setEdit({ ...edit, interpretation: e.target.value })} /></Field></div>
              <div className="sm:col-span-2"><Field label="Required action"><textarea className="input" rows={2} value={edit.required_action} onChange={(e) => setEdit({ ...edit, required_action: e.target.value })} /></Field></div>
              <Field label="Responsible department"><input className="input" value={edit.department} onChange={(e) => setEdit({ ...edit, department: e.target.value })} /></Field>
              <Field label="Responsible owner"><input className="input" value={edit.owner} onChange={(e) => setEdit({ ...edit, owner: e.target.value })} /></Field>
              <Field label="Deadline"><input className="input" value={edit.deadline} onChange={(e) => setEdit({ ...edit, deadline: e.target.value })} /></Field>
              <Field label="Risk level"><Select value={edit.risk_level} onChange={(v) => setEdit({ ...edit, risk_level: v })} options={["Critical", "High", "Medium", "Low"]} /></Field>
            </div>
          ) : (
            <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-3">
              <div className="sm:col-span-3"><dt className="text-xs text-slate-500">Plain-language interpretation</dt><dd className="text-slate-800">{data.interpretation}</dd></div>
              <div className="sm:col-span-3"><dt className="text-xs text-slate-500">Required action</dt><dd className="text-slate-800">{data.required_action}</dd></div>
              {[["Responsible entity", data.responsible_entity], ["Department", data.department], ["Owner", data.owner], ["Deadline", data.deadline],
                ["Effective date", fmtDate(data.effective_date)], ["Topic", data.topic_label], ["Risk category", data.risk_category],
                ["Risk level", <Badge key="r">{data.risk_level}</Badge>], ["Confidence", <Confidence key="c" value={data.confidence} />]].map(([k, v]) => (
                <div key={k}><dt className="text-xs text-slate-500">{k}</dt><dd className="text-slate-800">{v}</dd></div>
              ))}
            </dl>
          )}
          <div>
            <h4 className="mb-2 text-sm font-semibold text-slate-800">Why this was extracted</h4>
            <p className="mb-2 text-xs text-slate-500">Confidence is the sum of the rule points below; nothing is estimated by a model.</p>
            <table className="w-full text-sm">
              <tbody className="divide-y divide-slate-100">
                {data.confidence_breakdown.map((b, i) => (
                  <tr key={i}><td className="py-1.5 text-slate-700">{b.rule}</td><td className={`py-1.5 text-right tabular-nums ${b.points < 0 ? "text-red-700" : "text-slate-800"}`}>{b.points > 0 ? "+" : ""}{b.points}</td></tr>
                ))}
                <tr className="font-semibold"><td className="py-1.5">Confidence score</td><td className="py-1.5 text-right tabular-nums">{data.confidence}</td></tr>
              </tbody>
            </table>
          </div>
          <div>
            <h4 className="mb-2 text-sm font-semibold text-slate-800">Mapped policies and controls</h4>
            {data.mappings.length === 0 ? <p className="text-sm text-slate-500">No mappings.</p> : (
              <ul className="space-y-1.5">
                {data.mappings.map((m) => (
                  <li key={m.id} className="flex flex-wrap items-center gap-2 text-sm">
                    <span className="font-medium text-slate-800">{m.target_id}</span><span className="text-slate-600">{m.target_name}</span>
                    {m.control_status && <Badge>{m.control_status}</Badge>}
                    <span className="text-xs text-slate-400">score {m.score?.toFixed(2)} · {m.method}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
          {data.finding && (
            <div className="rounded-md border border-slate-200 p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2"><span className="font-medium">{data.finding.id}</span><Badge>{data.finding.status}</Badge><Badge>{data.finding.severity}</Badge><Badge>{data.finding.review_status}</Badge></div>
              <p className="mt-1 text-slate-600">{data.finding.gap_description}</p>
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}

export default function Obligations() {
  const [params] = useSearchParams();
  const [regulator, setRegulator] = useState("");
  const [risk, setRisk] = useState("");
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(null);
  const doc = params.get("document") || "";
  const query = new URLSearchParams({ ...(regulator && { regulator }), ...(risk && { risk }), ...(doc && { document_id: doc }) }).toString();
  const { data, error, loading, reload } = useApi(`/api/obligations${query ? "?" + query : ""}`);
  const rows = useMemo(() => {
    if (!data) return [];
    const s = q.trim().toLowerCase();
    return s ? data.filter((o) => [o.id, o.source_text, o.required_action, o.owner, o.clause_no].join(" ").toLowerCase().includes(s)) : data;
  }, [data, q]);

  return (
    <>
      <PageHeader title="Obligation register" description="Every obligation detected by the rule engine, with its exact source clause, page reference and the rules that triggered it." />
      <DemoNotice className="mb-4" />
      <Card bodyClass="p-0">
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-100 p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input className="input pl-9" placeholder="Search text, ID, owner or clause" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          <Select className="w-40" value={regulator} onChange={setRegulator} placeholder="All regulators" options={["RBI", "SEBI", "IRDAI", "DPDP", "Other"]} />
          <Select className="w-36" value={risk} onChange={setRisk} placeholder="All risk levels" options={["Critical", "High", "Medium", "Low"]} />
          {doc && <Badge tone="blue">Document {doc}</Badge>}
          <span className="text-xs text-slate-500">{rows.length} obligations</span>
        </div>
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : rows.length === 0 ? <Empty title="No obligations match these filters" /> : (
          <Table>
            <thead className="bg-slate-50"><tr>
              <th className="th">ID</th><th className="th">Source</th><th className="th">Obligation</th><th className="th">Owner</th>
              <th className="th">Deadline</th><th className="th">Risk</th><th className="th text-right">Confidence</th>
            </tr></thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((o) => (
                <tr key={o.id} className="cursor-pointer hover:bg-slate-50" onClick={() => setOpen(o.id)}>
                  <td className="td whitespace-nowrap font-medium text-brand-700">{o.id}</td>
                  <td className="td whitespace-nowrap text-slate-600">{o.regulator}<div className="text-xs text-slate-400">Clause {o.clause_no} · p.{o.page_no}</div></td>
                  <td className="td max-w-md text-slate-800">{o.required_action}</td>
                  <td className="td text-slate-600">{o.owner}<div className="text-xs text-slate-400">{o.department}</div></td>
                  <td className="td whitespace-nowrap text-slate-600">{o.deadline}</td>
                  <td className="td"><Badge>{o.risk_level}</Badge></td>
                  <td className="td text-right"><Confidence value={o.confidence} /></td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
      <ObligationDetail key={open || "none"} id={open} onClose={() => setOpen(null)} onChanged={reload} />
    </>
  );
}
