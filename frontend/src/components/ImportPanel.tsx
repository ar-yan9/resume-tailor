import { useState } from "react";
import { api, ApiError } from "../api";
import type { CertificateDraft, ProfileData, ProjectDraft } from "../types";

interface Props {
  profile: ProfileData;
  onMerge: (next: ProfileData) => void;
}

export default function ImportPanel({ profile, onMerge }: Props) {
  const [resumeWarnings, setResumeWarnings] = useState<string[]>([]);
  const [resumeBusy, setResumeBusy] = useState(false);
  const [certificate, setCertificate] = useState<CertificateDraft | null>(null);
  const [certificateBusy, setCertificateBusy] = useState(false);
  const [projectRef, setProjectRef] = useState("");
  const [project, setProject] = useState<ProjectDraft | null>(null);
  const [projectBusy, setProjectBusy] = useState(false);
  const [error, setError] = useState("");

  const handleResume = async (file: File | undefined) => {
    if (!file) return;
    setError("");
    setResumeBusy(true);
    try {
      const result = await api.importResume(file);
      onMerge(result.draft);
      setResumeWarnings(result.warnings);
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Import failed");
    } finally {
      setResumeBusy(false);
    }
  };

  const handleCertificate = async (file: File | undefined) => {
    if (!file) return;
    setError("");
    setCertificateBusy(true);
    try {
      setCertificate(await api.importCertificate(file));
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Import failed");
    } finally {
      setCertificateBusy(false);
    }
  };

  const handleProject = async () => {
    setError("");
    setProjectBusy(true);
    try {
      setProject(await api.importProject(projectRef));
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Import failed");
    } finally {
      setProjectBusy(false);
    }
  };

  const addCertificate = () => {
    if (!certificate) return;
    onMerge({ ...profile, certifications: [...profile.certifications, { ...certificate }] });
    setCertificate(null);
  };

  const addProject = () => {
    if (!project) return;
    onMerge({
      ...profile,
      projects: [
        ...profile.projects,
        { name: project.name, link: project.link, stack: project.stack, bullets: project.bullets },
      ],
    });
    setProject(null);
    setProjectRef("");
  };

  return (
    <section className="card">
      <div className="card-head">
        <h3>Import</h3>
        <span className="tag">Nothing is saved until you confirm</span>
      </div>

      {error && <div className="banner soft">{error}</div>}

      <div className="grid">
        <div>
          <span className="label">Old resume</span>
          <p className="muted" style={{ fontSize: 13.5 }}>
            PDF, DOCX or TXT. It is parsed into sections and fills the form below, so you can correct it
            before saving.
          </p>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            disabled={resumeBusy}
            onChange={(event) => handleResume(event.target.files?.[0])}
          />
          {resumeWarnings.length > 0 && (
            <ul className="list" style={{ marginTop: 10 }}>
              {resumeWarnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          )}
        </div>

        <hr className="rule" />

        <div>
          <span className="label">Certificate</span>
          <p className="muted" style={{ fontSize: 13.5 }}>
            Drop the certificate PDF, photo or screenshot. The issuer, title, date, credential ID and
            verify link are read with local OCR, then shown here for you to check. If nothing readable
            comes out, it asks you to type the fields rather than guess.
          </p>
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.webp"
            disabled={certificateBusy}
            onChange={(event) => handleCertificate(event.target.files?.[0])}
          />
          {certificate && (
            <div className="card" style={{ marginTop: 12 }}>
              <div className="grid two">
                <label className="field">
                  <span>Title</span>
                  <input
                    value={certificate.title}
                    onChange={(event) => setCertificate({ ...certificate, title: event.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Issuer</span>
                  <input
                    value={certificate.issuer}
                    onChange={(event) => setCertificate({ ...certificate, issuer: event.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Date</span>
                  <input
                    value={certificate.date}
                    onChange={(event) => setCertificate({ ...certificate, date: event.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Credential ID</span>
                  <input
                    value={certificate.credential_id}
                    onChange={(event) => setCertificate({ ...certificate, credential_id: event.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Verify link</span>
                  <input
                    value={certificate.url}
                    onChange={(event) => setCertificate({ ...certificate, url: event.target.value })}
                  />
                </label>
              </div>
              <p className="muted" style={{ fontSize: 12.5, marginTop: 8 }}>
                Confidence: {certificate.confidence}
                {certificate.warnings.length > 0 ? ` · ${certificate.warnings[0]}` : ""}
              </p>
              <div className="actions">
                <button type="button" className="small" onClick={addCertificate}>
                  Add to profile
                </button>
                <button type="button" className="ghost small" onClick={() => setCertificate(null)}>
                  Discard
                </button>
              </div>
            </div>
          )}
        </div>

        <hr className="rule" />

        <div>
          <span className="label">Project from GitHub</span>
          <p className="muted" style={{ fontSize: 13.5 }}>
            Paste a repository link. The name, stack and a draft description come from the repo, and you
            edit them before they reach the resume.
          </p>
          <div className="row">
            <input
              value={projectRef}
              placeholder="https://github.com/ar-yan9/session-gate"
              onChange={(event) => setProjectRef(event.target.value)}
              style={{ maxWidth: 420 }}
            />
            <button type="button" className="ghost small" disabled={projectBusy} onClick={handleProject}>
              {projectBusy ? "Reading..." : "Read repo"}
            </button>
          </div>
          {project && (
            <div className="card" style={{ marginTop: 12 }}>
              <div className="grid two">
                <label className="field">
                  <span>Name</span>
                  <input value={project.name} onChange={(event) => setProject({ ...project, name: event.target.value })} />
                </label>
                <label className="field">
                  <span>Link</span>
                  <input value={project.link} onChange={(event) => setProject({ ...project, link: event.target.value })} />
                </label>
                <label className="field">
                  <span>Stack</span>
                  <input
                    value={project.stack.join(", ")}
                    onChange={(event) =>
                      setProject({
                        ...project,
                        stack: event.target.value.split(",").map((part) => part.trim()).filter(Boolean),
                      })
                    }
                  />
                </label>
              </div>
              <label className="field" style={{ marginTop: 10 }}>
                <span>Bullets (one per line)</span>
                <textarea
                  value={project.bullets.join("\n")}
                  onChange={(event) =>
                    setProject({
                      ...project,
                      bullets: event.target.value.split("\n").map((line) => line.trim()).filter(Boolean),
                    })
                  }
                />
              </label>
              <ul className="list">
                {project.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
              <div className="actions">
                <button type="button" className="small" onClick={addProject}>
                  Add to profile
                </button>
                <button type="button" className="ghost small" onClick={() => setProject(null)}>
                  Discard
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
