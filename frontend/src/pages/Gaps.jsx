import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fmtDate, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, Confidence, Empty, ErrorBox, Loading, Modal, PageHeader, Select, Table } from "../components/ui.jsx";
import { FindingDetail } from "./Review.jsx";

export default function Gaps() {
  const nav = useNavigate();
  const [f, setF] = useState({ regulator: "", severity: "", department: "", status: "", review_status: "" });
  const [hideCompliant, setHideCompliant] = useState(true);
  const [open, setOpen] = useState(null);
  const { data, error, loading, reload } = useApi("/api/findings");
  const departments = useMemo(() => [...new Set((data || []).map((x) => x.department))].sort(), [data]);
  const rows = (data || []).filter((x) =>
    (!f.regulator || x.regulator === f.regulator) && (!f.severity || x.severity === f.severity) && (!f.department || x.department === f.department) &&
    (!f.status || x.status === f.status) && (!f.review_status || x.review_status === f.review_status) && (!hideCompliant || f.status || x.status !== "Compliant"));
  const set = (k) => (v) => setF({ ...f, [k]: v });

  return (
    <>
      <PageHeader title="Compliance gaps" description="Assessment of each obligation against the mapped controls. Status is derived from control implementation state, coverage notes and timeline checks." />
      <Card bodyClass="p-0">
        <div className="grid gap-3 border-b border-slate-100 p-4 sm:grid-cols-3 xl:grid-cols-6">
          <Select value={f.regulator} onChange={set("regulator")} placeholder="All regulators" options={["RBI", "SEBI", "IRDAI", "DPDP", "Other"]} />
          <Select value={f.severity} onChange={set("severity")} placeholder="All severities" options={["Critical", "High", "Medium", "Low"]} />
          <Select value={f.department} onChange={set("department")} placeholder="All departments" options={departments} />
          <Select value={f.status} onChange={set("status")} placeholder="All statuses" options={["Compliant", "Partially Compliant", "Non-Compliant", "Not Assessed"]} />
          <Select value={f.review_status} onChange={set("review_status")} placeholder="All review states" options={["Pending", "Edited", "Approved", "Rejected"]} />
          <label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" checked={hideCompliant} onChange={(e) => setHideCompliant(e.target.checked)} />Hide compliant</label>
        </div>
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : rows.length === 0 ? <Empty title="No findings match these filters" /> : (
          <Table>
            <thead className="bg-slate-50"><tr>
              <th className="th">Finding</th><th className="th">Obligation and clause</th><th className="th">Policy / control</th><th className="th">Gap</th>
              <th className="th">Severity</th><th className="th text-right">Conf.</th><th className="th">Owner and due</th><th className="th">Review</th>
            </tr></thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((x) => (
                <tr key={x.id} className="cursor-pointer hover:bg-slate-50" onClick={() => setOpen(x.id)}>
                  <td className="td whitespace-nowrap"><div className="font-medium text-brand-700">{x.id}</div><div className="mt-1"><Badge>{x.status}</Badge></div></td>
                  <td className="td max-w-xs"><div className="text-slate-800">{x.required_action}</div><div className="text-xs text-slate-400">{x.obligation_id} · {x.regulator} clause {x.clause_no}</div></td>
                  <td className="td whitespace-nowrap text-xs text-slate-600"><div>{x.affected_policies.join(", ") || "—"}</div><div>{x.affected_controls.join(", ") || "No control"}</div></td>
                  <td className="td max-w-sm text-xs text-slate-600"><div>{x.gap_description}</div><div className="mt-1 text-slate-500"><span className="font-medium">Remediation:</span> {x.recommendation}</div></td>
                  <td className="td"><Badge>{x.severity}</Badge></td>
                  <td className="td text-right"><Confidence value={x.confidence} /></td>
                  <td className="td whitespace-nowrap text-sm text-slate-600">{x.owner}<div className="text-xs text-slate-400">{fmtDate(x.due_date)}</div></td>
                  <td className="td"><Badge>{x.review_status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
      <Modal open={!!open} onClose={() => setOpen(null)} wide title="Finding detail"
        footer={<Button onClick={() => nav(`/review?finding=${open}`)}>Open in Officer Review</Button>}>
        {open && <FindingDetail key={open} id={open} compact />}
      </Modal>
    </>
  );
}
