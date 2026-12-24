import { useEffect, useState } from "react";
import { api, ApiError } from "../api";
import ResumePreview from "../components/ResumePreview";
import type { VersionDetail, VersionRow } from "../types";

export default function Versions() {
  const [rows, setRows] = useState<VersionRow[]>([]);
  const [open, setOpen] = useState<VersionDetail | null>(null);
  const [message, setMessage] = useState("");

  const load = async () => {
    try {
      setRows(await api.listVersions());
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not load versions");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openVersion = async (id: number) => {
    try {
      setOpen(await api.getVersion(id));
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not open that version");
    }
  };

  const remove = async (id: number) => {
    try {
      await api.deleteVersion(id);
      if (open?.id === id) setOpen(null);
      await load();
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not delete that version");
    }
  };

  const download = async (detail: VersionDetail) => {
    try {
      await api.download("pdf", {
        document: detail.document,
        application_id: detail.application_id,
        template: detail.template,
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        const detailBody = err.detail as { message?: string };
        setMessage(detailBody?.message ?? "This version no longer clears the gate.");
      } else {
        setMessage(err instanceof ApiError ? String(err.detail) : "Download failed");
      }
    }
  };

  return (
    <div>
      <h1>Saved versions</h1>
      <p className="muted">One row per application. Open an old one, or download it again.</p>
      {message && <div className="banner soft">{message}</div>}

      {rows.length === 0 ? (
        <div className="empty">No saved versions yet. Build one and press Save this version.</div>
      ) : (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Label</th>
                <th>Score</th>
                <th>Template</th>
                <th>Saved</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td>{row.label || "Untitled"}</td>
                  <td className="mono">{row.score}</td>
                  <td>{row.template}</td>
                  <td className="mono">{new Date(row.created_at).toLocaleString()}</td>
                  <td>
                    <div className="row">
                      <button type="button" className="ghost small" onClick={() => openVersion(row.id)}>
                        Open
                      </button>
                      <button type="button" className="link" onClick={() => remove(row.id)}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {open && (
        <div style={{ marginTop: 24 }}>
          <div className="card-head">
            <h2>{open.label || "Version"}</h2>
            <div className="row">
              <button type="button" className="ghost small" onClick={() => download(open)}>
                Download PDF
              </button>
              <button type="button" className="ghost small" onClick={() => setOpen(null)}>
                Close
              </button>
            </div>
          </div>
          <ResumePreview document={open.document} template={open.template} />
        </div>
      )}
    </div>
  );
}
