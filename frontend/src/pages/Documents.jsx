import { useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Upload, FileText } from "lucide-react";
import { api, fmtDate, useApi } from "../lib/api.jsx";
import { Badge, Button, Card, Confidence, DemoNotice, Empty, ErrorBox, Field, Loading, Modal, PageHeader, Select, Table, useToast } from "../components/ui.jsx";

const REGULATORS = ["RBI", "SEBI", "IRDAI", "DPDP", "Other"];

function UploadModal({ open, onClose, onDone }) {
  const toast = useToast();
  const empty = { title: "", regulator: "RBI", reference_no: "", publication_date: "", effective_date: "", doc_type: "Circular" };
  const [form, setForm] = useState(empty);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const set = (k) => (v) => setForm((f) => ({ ...f, [k]: v }));

  const submit = async () => {
    setError(null);
    if (!file) return setError("Choose a PDF file to upload.");
    if (!file.name.toLowerCase().endsWith(".pdf")) return setError("Only PDF files are accepted.");
    if (file.size > 15 * 1024 * 1024) return setError("PDF exceeds the 15 MB limit.");
    if (!form.title.trim()) return setError("Enter the regulation title.");
    const fd = new FormData();
    fd.append("file", file);
    Object.entries(form).forEach(([k, v]) => fd.append(k, v));
    setBusy(true);
    try {
      const r = await api("/api/documents/upload", { method: "POST", form: fd });
      toast(r.message);
      setForm(empty); setFile(null);
      onDone(r.document_id);
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  return (
    <Modal open={open} onClose={onClose} title="Upload regulatory document"
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button icon={Upload} loading={busy} onClick={submit}>Upload and extract</Button></>}>
      <div className="space-y-4">
        <Field label="PDF file" hint="Text-based PDF up to 15 MB. Scanned images need OCR before upload.">
          <input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files[0] || null)}
            className="block w-full text-sm text-slate-600 file:mr-3 file:rounded-md file:border-0 file:bg-brand-50 file:px-3 file:py-2 file:text-sm file:font-medium file:text-brand-700 hover:file:bg-brand-100" />
        </Field>
        <Field label="Regulation title"><input className="input" value={form.title} onChange={(e) => set("title")(e.target.value)} placeholder="e.g. Use of Public Cloud Services" /></Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Regulator"><Select value={form.regulator} onChange={set("regulator")} options={REGULATORS} /></Field>
          <Field label="Document type"><Select value={form.doc_type} onChange={set("doc_type")} options={["Circular", "Master Direction", "Guidelines", "Notification", "Act", "Rules"]} /></Field>
          <Field label="Circular / reference number"><input className="input" value={form.reference_no} onChange={(e) => set("reference_no")(e.target.value)} /></Field>
          <div />
          <Field label="Publication date"><input type="date" className="input" value={form.publication_date} onChange={(e) => set("publication_date")(e.target.value)} /></Field>
          <Field label="Effective date"><input type="date" className="input" value={form.effective_date} onChange={(e) => set("effective_date")(e.target.value)} /></Field>
        </div>
        <p className="text-xs text-slate-500">Extracted text is stored exactly as it appears in the PDF, with page numbers, so every obligation can be traced to its source.</p>
        {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      </div>
    </Modal>
  );
}

function Preview({ id, onClose }) {
  const { data, error, loading } = useApi(id ? `/api/documents/${id}` : null);
  const [page, setPage] = useState(null);
  return (
    <Modal open={!!id} onClose={onClose} wide title={data ? data.title : "Document"}>
      {loading && <Loading />}
      {error && <ErrorBox message={error} />}
      {data && (
        <div className="space-y-4">
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-4">
            {[["Regulator", data.regulator], ["Reference", data.reference_no], ["Published", fmtDate(data.publication_date)], ["Effective", fmtDate(data.effective_date)],
              ["Type", data.doc_type], ["Pages", data.page_count], ["Obligations", data.obligation_count], ["Status", <Badge key="s">{data.status}</Badge>]].map(([k, v]) => (
              <div key={k}><dt className="text-xs text-slate-500">{k}</dt><dd className="text-slate-800">{v}</dd></div>
            ))}
          </dl>
          <p className="text-xs text-slate-500">{data.source_note}</p>
          <div className="grid gap-4 lg:grid-cols-5">
            <div className="lg:col-span-3">
              <div className="mb-2 flex gap-1">
                {data.pages.map((p) => (
                  <button key={p.page_no} onClick={() => setPage(p.page_no)}
                    className={`rounded px-2.5 py-1 text-xs font-medium ${(page ?? data.pages[0]?.page_no) === p.page_no ? "bg-navy-900 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>
                    Page {p.page_no}
                  </button>
                ))}
              </div>
              <pre className="max-h-[45vh] overflow-auto whitespace-pre-wrap rounded-md border border-slate-200 bg-slate-50 p-4 font-sans text-[13px] leading-relaxed text-slate-700">
                {(data.pages.find((p) => p.page_no === (page ?? data.pages[0]?.page_no))?.text) || "No text on this page."}
              </pre>
            </div>
            <div className="lg:col-span-2">
              <h4 className="mb-2 text-sm font-semibold text-slate-800">Extracted obligations</h4>
              {data.obligations.length === 0 && <p className="text-sm text-slate-500">No obligation statements were detected.</p>}
              <ul className="max-h-[45vh] space-y-2 overflow-auto">
                {data.obligations.map((o) => (
                  <li key={o.id} className="rounded-md border border-slate-200 p-3">
                    <div className="flex items-center justify-between text-xs text-slate-500">
                      <button onClick={() => setPage(o.page_no)} className="font-medium text-brand-700 hover:underline">{o.id} · Clause {o.clause_no} · p.{o.page_no}</button>
                      <Confidence value={o.confidence} />
                    </div>
                    <p className="mt-1 text-sm text-slate-700">{o.required_action}</p>
                    <div className="mt-1.5"><Badge>{o.risk_level}</Badge></div>
                  </li>
                ))}
              </ul>
              <Link to={`/obligations?document=${data.id}`} className="mt-3 inline-block text-sm font-medium text-brand-700 hover:underline">Open in Obligation Register</Link>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}

export default function Documents() {
  const { data, error, loading, reload } = useApi("/api/documents");
  const [upload, setUpload] = useState(false);
  const [preview, setPreview] = useState(null);
  return (
    <>
      <PageHeader title="Regulatory updates" description="Circulars and directions under monitoring. Upload a PDF to extract obligations, map them to policies and controls, and send findings for review."
        actions={<Button icon={Upload} onClick={() => setUpload(true)}>Upload PDF</Button>} />
      <DemoNotice className="mb-4" />
      <Card bodyClass="p-0">
        {loading && !data ? <Loading /> : error ? <div className="p-4"><ErrorBox message={error} onRetry={reload} /></div> : data.length === 0 ? (
          <Empty title="No documents yet">Upload a regulatory PDF to start.</Empty>
        ) : (
          <Table>
            <thead className="bg-slate-50"><tr>
              <th className="th">Regulation</th><th className="th">Regulator</th><th className="th">Reference</th><th className="th">Published</th>
              <th className="th">Effective</th><th className="th">Type</th><th className="th text-right">Obligations</th><th className="th">Status</th><th className="th" />
            </tr></thead>
            <tbody className="divide-y divide-slate-100">
              {data.map((d) => (
                <tr key={d.id} className="hover:bg-slate-50/60">
                  <td className="td">
                    <div className="flex items-start gap-2"><FileText className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                      <div><div className="font-medium text-slate-800">{d.title}</div>
                        <div className="text-xs text-slate-400">{d.id}{d.is_demo ? " · synthetic demo text" : d.filename ? ` · ${d.filename}` : ""}</div></div></div>
                  </td>
                  <td className="td">{d.regulator}</td>
                  <td className="td whitespace-nowrap text-slate-600">{d.reference_no}</td>
                  <td className="td whitespace-nowrap text-slate-600">{fmtDate(d.publication_date)}</td>
                  <td className="td whitespace-nowrap text-slate-600">{fmtDate(d.effective_date)}</td>
                  <td className="td text-slate-600">{d.doc_type}</td>
                  <td className="td text-right tabular-nums">{d.obligation_count}</td>
                  <td className="td"><Badge>{d.status}</Badge></td>
                  <td className="td"><Button size="sm" variant="secondary" icon={Eye} onClick={() => setPreview(d.id)}>Preview</Button></td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>
      <UploadModal open={upload} onClose={() => setUpload(false)} onDone={(id) => { setUpload(false); reload(); setPreview(id); }} />
      <Preview key={preview || "none"} id={preview} onClose={() => setPreview(null)} />
    </>
  );
}
