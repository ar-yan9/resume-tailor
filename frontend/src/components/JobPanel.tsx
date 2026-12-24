import { useState } from "react";
import { api, ApiError } from "../api";
import type { Application, Gaps, JdAnalysis } from "../types";

interface Props {
  onSaved: (application: Application) => void;
  initial?: Application | null;
}

export default function JobPanel({ onSaved, initial }: Props) {
  const [company, setCompany] = useState(initial?.company ?? "");
  const [roleTitle, setRoleTitle] = useState(initial?.role_title ?? "");
  const [jdText, setJdText] = useState(initial?.jd_text ?? "");
  const [analysis, setAnalysis] = useState<JdAnalysis | null>(initial?.analysis ?? null);
  const [gaps, setGaps] = useState<Gaps | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const run = async (mode: "analyse" | "save") => {
    setError("");
    if (!jdText.trim()) {
      setError("Paste the job description first.");
      return;
    }
    setBusy(true);
    try {
      if (mode === "analyse") {
        const result = await api.analyse(jdText);
        setAnalysis(result.analysis);
        setGaps(result.gaps);
        if (!company && result.analysis.company) setCompany(result.analysis.company);
        if (!roleTitle && result.analysis.role_title) setRoleTitle(result.analysis.role_title);
      } else {
        const saved = await api.createApplication(company, roleTitle, jdText);
        setAnalysis(saved.analysis);
        onSaved(saved);
      }
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail) : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack">
      <section className="card">
        <div className="card-head">
          <h3>The job</h3>
          <span className="tag">Step 1</span>
        </div>
        <div className="grid two">
          <label className="field">
            <span>Company</span>
            <input value={company} onChange={(event) => setCompany(event.target.value)} />
          </label>
          <label className="field">
            <span>Role</span>
            <input value={roleTitle} onChange={(event) => setRoleTitle(event.target.value)} />
          </label>
        </div>
        <label className="field" style={{ marginTop: 12 }}>
          <span>Job description</span>
          <textarea
            value={jdText}
            style={{ minHeight: 220 }}
            placeholder="Paste the full posting here. Requirement headings are used to separate must-haves from nice-to-haves."
            onChange={(event) => setJdText(event.target.value)}
          />
        </label>
        {error && <div className="banner soft" style={{ marginTop: 12 }}>{error}</div>}
        <div className="actions">
          <button type="button" className="ghost" disabled={busy} onClick={() => run("analyse")}>
            {busy ? "Reading..." : "Analyse description"}
          </button>
          <button type="button" disabled={busy} onClick={() => run("save")}>
            Save this job
          </button>
        </div>
      </section>

      {analysis && (
        <section className="card">
          <div className="card-head">
            <h3>What the job asks for</h3>
            <span className="tag">
              {analysis.must_have.length} must-have · {analysis.nice_to_have.length} nice-to-have
            </span>
          </div>

          {analysis.notes.map((note) => (
            <p className="note" key={note}>
              {note}
            </p>
          ))}

          <span className="label" style={{ marginTop: 12 }}>
            Must have
          </span>
          <div className="chips">
            {analysis.must_have.length === 0 && <span className="muted">None detected.</span>}
            {analysis.must_have.map((item) => (
              <span className="chip" key={item.skill}>
                {item.skill}
              </span>
            ))}
          </div>

          <span className="label" style={{ marginTop: 14 }}>
            Nice to have
          </span>
          <div className="chips">
            {analysis.nice_to_have.length === 0 && <span className="muted">None detected.</span>}
            {analysis.nice_to_have.map((item) => (
              <span className="chip" key={item.skill}>
                {item.skill}
              </span>
            ))}
          </div>

          {gaps && (
            <>
              <hr className="rule" />
              <span className="label">Your gaps</span>
              <p className="muted" style={{ fontSize: 13.5 }}>
                Add only what is true. A keyword you cannot defend in an interview costs more than it
                earns.
              </p>
              <div className="chips">
                {gaps.missing_must.length === 0 && gaps.missing_nice.length === 0 && (
                  <span className="muted">You cover every keyword this job lists.</span>
                )}
                {gaps.missing_must.map((skill) => (
                  <span className="chip missing" key={skill}>
                    {skill} · must
                  </span>
                ))}
                {gaps.missing_nice.map((skill) => (
                  <span className="chip missing" key={skill}>
                    {skill} · nice
                  </span>
                ))}
              </div>
            </>
          )}
        </section>
      )}
    </div>
  );
}
