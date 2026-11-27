import { Link } from "react-router-dom";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { FileText, ListChecks, ShieldAlert, AlertOctagon, UserCheck, CheckCircle2 } from "lucide-react";
import { fmtDate, fmtDateTime, useApi } from "../lib/api.jsx";
import { Badge, Card, DemoNotice, ErrorBox, Loading, PageHeader, Table } from "../components/ui.jsx";

const REG_COLORS = { RBI: "#1D4ED8", SEBI: "#0F766E", IRDAI: "#7C3AED", DPDP: "#64748B" };
const STATUS_COLORS = { Compliant: "#15803D", "Partially Compliant": "#D97706", "Non-Compliant": "#B91C1C", "Pending Review": "#94A3B8" };
const RISK_COLORS = { Critical: "#B91C1C", High: "#EA580C", Medium: "#D97706", Low: "#64748B" };

function Kpi({ label, value, icon: Icon, to, tone = "text-slate-900", sub }) {
  return (
    <Link to={to} className="group rounded-lg border border-slate-200 bg-white p-4 shadow-card hover:border-brand-600/40">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-500">{label}</span>
        <Icon className="h-4 w-4 text-slate-400 group-hover:text-brand-600" />
      </div>
      <div className={`mt-2 text-2xl font-semibold tabular-nums ${tone}`}>{value}</div>
      {sub && <div className="mt-0.5 text-xs text-slate-400">{sub}</div>}
    </Link>
  );
}

export default function Dashboard() {
  const { data, error, loading, reload } = useApi("/api/dashboard");
  if (loading && !data) return <Loading />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;
  const k = data.kpis;
  return (
    <>
      <PageHeader title="Compliance overview"
        description={`All figures are calculated live from the regulatory, finding and task records. Deadlines are measured from the demo reference date, ${fmtDate(data.reference_date)}.`} />
      <DemoNotice className="mb-5" />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Kpi label="Regulations monitored" value={k.regulations} icon={FileText} to="/updates" />
        <Kpi label="Obligations extracted" value={k.obligations} icon={ListChecks} to="/obligations" />
        <Kpi label="Open compliance gaps" value={k.open_gaps} icon={ShieldAlert} to="/gaps" tone="text-amber-700" />
        <Kpi label="Critical risk findings" value={k.critical} icon={AlertOctagon} to="/gaps" tone="text-red-700" />
        <Kpi label="Pending officer approvals" value={k.pending_approvals} icon={UserCheck} to="/review" tone="text-brand-700" />
        <Kpi label="Completed remediation tasks" value={k.completed_tasks} icon={CheckCircle2} to="/actions" tone="text-emerald-700" sub={`of ${k.total_tasks} active tasks`} />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <Card title="Regulatory activity by quarter" className="xl:col-span-2">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={data.activity} margin={{ left: -20, right: 8 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#64748B" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                <Tooltip cursor={{ fill: "#F1F5F9" }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                {data.regulators.map((r) => <Bar key={r} dataKey={r} stackId="a" fill={REG_COLORS[r] || "#94A3B8"} maxBarSize={36} />)}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Compliance status">
          <div className="h-64">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={data.compliance_status} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2}>
                  {data.compliance_status.map((s) => <Cell key={s.name} fill={STATUS_COLORS[s.name]} />)}
                </Pie>
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-slate-500">Findings count toward a status only after officer approval; unreviewed findings appear as Pending Review.</p>
        </Card>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <Card title="Risk distribution of open gaps">
          <div className="h-56">
            <ResponsiveContainer>
              <BarChart data={data.risk_distribution} layout="vertical" margin={{ left: 0, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E2E8F0" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: "#64748B" }} />
                <YAxis type="category" dataKey="name" width={64} tick={{ fontSize: 12, fill: "#334155" }} />
                <Tooltip cursor={{ fill: "#F1F5F9" }} />
                <Bar dataKey="value" name="Findings" maxBarSize={22}>
                  {data.risk_distribution.map((r) => <Cell key={r.name} fill={RISK_COLORS[r.name]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Upcoming deadlines" className="xl:col-span-2" bodyClass="p-0"
          action={<Link to="/actions" className="text-xs font-medium text-brand-700 hover:underline">Open Action Center</Link>}>
          <Table>
            <thead className="bg-slate-50"><tr><th className="th">Task</th><th className="th">Owner</th><th className="th">Due</th><th className="th">Urgency</th></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {data.upcoming.map((a) => (
                <tr key={a.id}>
                  <td className="td"><div className="font-medium text-slate-800">{a.title}</div><div className="text-xs text-slate-400">{a.id} · {a.status}</div></td>
                  <td className="td text-slate-600">{a.owner}</td>
                  <td className="td whitespace-nowrap text-slate-600">{fmtDate(a.due_date)}<div className="text-xs text-slate-400">{a.days_left < 0 ? `${-a.days_left} days late` : `${a.days_left} days left`}</div></td>
                  <td className="td"><Badge>{a.urgency}</Badge></td>
                </tr>
              ))}
            </tbody>
          </Table>
        </Card>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Card title="Recent regulatory updates" bodyClass="p-0"
          action={<Link to="/updates" className="text-xs font-medium text-brand-700 hover:underline">All documents</Link>}>
          <ul className="divide-y divide-slate-100">
            {data.recent_documents.map((d) => (
              <li key={d.id} className="flex items-start justify-between gap-3 px-5 py-3">
                <div>
                  <div className="text-sm font-medium text-slate-800">{d.title}</div>
                  <div className="text-xs text-slate-500">{d.regulator} · {d.reference_no} · {fmtDate(d.publication_date)}</div>
                </div>
                <Badge>{d.status}</Badge>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Recent activity" bodyClass="p-0"
          action={<Link to="/audit" className="text-xs font-medium text-brand-700 hover:underline">Audit trail</Link>}>
          <ul className="divide-y divide-slate-100">
            {data.recent_activity.map((e) => (
              <li key={e.id} className="px-5 py-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium text-slate-800">{e.action}</span>
                  <span className="whitespace-nowrap text-xs text-slate-400">{fmtDateTime(e.ts)}</span>
                </div>
                <div className="text-xs text-slate-500">{e.user_name} · {e.description}</div>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}
