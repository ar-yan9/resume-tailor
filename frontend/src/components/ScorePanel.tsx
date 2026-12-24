import type { BuildResult } from "../types";

interface Props {
  build: BuildResult | null;
  template: string;
  onTemplate: (template: string) => void;
  onBuild: () => void;
  onExport: (format: "pdf" | "docx" | "txt") => void;
  onSaveVersion: () => void;
  onCoverLetter: () => void;
  busy: boolean;
  message: string;
}

const TEMPLATES = [
  { key: "classic", label: "Classic" },
  { key: "compact", label: "Compact" },
  { key: "modern", label: "Modern" },
];

export default function ScorePanel({
  build,
  template,
  onTemplate,
  onBuild,
  onExport,
  onSaveVersion,
  onCoverLetter,
  busy,
  message,
}: Props) {
  const unlocked = !!build && build.score >= build.threshold;

  return (
    <div className="stack">
      <section className="card">
        <div className="card-head">
          <h3>Rubric score</h3>
          <span className="tag">{build ? `${build.threshold} to unlock downloads` : "Not scored yet"}</span>
        </div>

        <div className="row">
          <span className="tag">Template</span>
          {TEMPLATES.map((item) => (
            <button
              key={item.key}
              type="button"
              className={template === item.key ? "small" : "ghost small"}
              onClick={() => onTemplate(item.key)}
            >
              {item.label}
            </button>
          ))}
          <button type="button" className="ghost small" onClick={onBuild} disabled={busy}>
            {busy ? "Scoring..." : "Build and score"}
          </button>
        </div>

        {build && (
          <>
            <div className="score-head" style={{ marginTop: 18 }}>
              <span className="score-number" data-testid="score">
                {build.score}
              </span>
              <span className="score-meta">
                out of 100 · {unlocked ? "downloads unlocked" : `${build.threshold - build.score} points short`}
              </span>
            </div>
            <div className="meter">
              <i style={{ width: `${build.score}%` }} />
              <span className="meter-threshold" style={{ left: `${build.threshold}%` }} />
            </div>

            <ul className="breakdown">
              {build.breakdown.map((item) => (
                <li key={item.key}>
                  <div className="line">
                    <span>{item.label}</span>
                    <span className="points">
                      {item.score.toFixed(1)} / {item.max_score}
                    </span>
                  </div>
                  <div className="detail">{item.detail}</div>
                </li>
              ))}
            </ul>

            {build.suggestions.length > 0 && (
              <>
                <hr className="rule" />
                <span className="label">To move the score</span>
                <ul className="list">
                  {build.suggestions.map((suggestion) => (
                    <li key={suggestion}>{suggestion}</li>
                  ))}
                </ul>
              </>
            )}

            <hr className="rule" />
            <span className="label">Download</span>
            {!unlocked && (
              <div className="banner soft" data-testid="gate-message">
                Downloads open at {build.threshold}. The server checks the score again on every export,
                so this cannot be bypassed from the page.
              </div>
            )}
            <div className="actions">
              <button type="button" disabled={!unlocked || busy} onClick={() => onExport("pdf")}>
                PDF
              </button>
              <button type="button" className="ghost" disabled={!unlocked || busy} onClick={() => onExport("docx")}>
                DOCX
              </button>
              <button type="button" className="ghost" disabled={!unlocked || busy} onClick={() => onExport("txt")}>
                Text
              </button>
            </div>
            <div className="actions">
              <button type="button" className="ghost small" onClick={onSaveVersion} disabled={busy}>
                Save this version
              </button>
              <button type="button" className="ghost small" onClick={onCoverLetter} disabled={busy}>
                Cover letter
              </button>
            </div>
          </>
        )}
        {message && <p className="note" style={{ marginTop: 12 }}>{message}</p>}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>How the score works</h3>
          <span className="tag">Published rubric</span>
        </div>
        <p className="muted" style={{ fontSize: 13.5 }}>
          There is no universal ATS number. This is a fixed checklist, and every point below is a rule
          you can check yourself. It is not an ATS and does not predict hiring outcomes.
        </p>
        <ul className="list">
          <li>Contact block, 8 points</li>
          <li>Standard headings, 8</li>
          <li>Single column, 6</li>
          <li>Machine-readable text, 4</li>
          <li>Job keyword coverage, 26</li>
          <li>Bullets with numbers, 16</li>
          <li>Action verbs, 8</li>
          <li>Dates on every entry, 10</li>
          <li>Length, 4</li>
          <li>No keyword stuffing, 10</li>
        </ul>
      </section>
    </div>
  );
}
