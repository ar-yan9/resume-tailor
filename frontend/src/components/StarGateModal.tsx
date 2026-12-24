import { useEffect, useState } from "react";
import { api, ApiError } from "../api";

interface Props {
  open: boolean;
  repo: string;
  baseline: number | null;
  onClose: () => void;
  onPassed: () => void;
}

type CheckState = "idle" | "checking" | "still" | "not-up" | "passed";

export default function StarGateModal({ open, repo, baseline, onClose, onPassed }: Props) {
  const [state, setState] = useState<CheckState>("idle");
  const [current, setCurrent] = useState<number | null>(null);
  const [count, setCount] = useState<number | null>(baseline);

  useEffect(() => {
    if (!open) return;
    setState("idle");
    setCurrent(null);
    api
      .starGateState()
      .then((result) => {
        setCount(result.baseline);
      })
      .catch(() => {
        /* the baseline we already have is enough to render the popup */
      });
  }, [open]);

  if (!open) return null;

  const check = async () => {
    setState("checking");
    try {
      const result = await api.starGateCheck();
      setCurrent(result.current);
      setCount(result.baseline ?? count);
      if (result.passed) {
        setState("passed");
        onPassed();
      } else {
        setState("not-up");
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) setState("still");
      else setState("still");
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Star the repository to keep building"
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(20,20,20,0.35)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 16,
        zIndex: 50,
      }}
    >
      <div className="card" style={{ maxWidth: 460, width: "100%", background: "var(--paper)" }}>
        <div className="card-head">
          <h3>One more resume needs a star</h3>
          <button type="button" className="link" onClick={onClose} aria-label="Close">
            Close
          </button>
        </div>
        <p className="muted" style={{ fontSize: 13.5 }}>
          Your first resume was free. To keep building, star the repository on GitHub, then press
          check. The count is read from GitHub, so it may take a moment to update.
        </p>
        <p>
          <a href={`https://github.com/${repo}`} target="_blank" rel="noreferrer">
            github.com/{repo}
          </a>
        </p>
        <p className="mono" style={{ fontSize: 12.5, color: "var(--muted)" }}>
          stars when this opened: {count ?? "reading..."}
          {current !== null ? ` · now: ${current}` : ""}
        </p>

        {state === "not-up" && (
          <div className="banner soft" data-testid="gate-not-up">
            The count has not gone up yet. Star the repository, then check again.
          </div>
        )}
        {state === "still" && (
          <div className="banner soft" data-testid="gate-still">
            Still checking: GitHub did not answer. Nothing is blocked, only this build. Try again.
          </div>
        )}
        {state === "passed" && (
          <div className="banner soft" data-testid="gate-passed">
            Count went up. Continuing.
          </div>
        )}

        <div className="actions">
          <button type="button" onClick={check} disabled={state === "checking"}>
            {state === "checking" ? "Checking..." : "I starred it, check"}
          </button>
          <a
            className="ghost"
            href={`https://github.com/${repo}`}
            target="_blank"
            rel="noreferrer"
            style={{ border: "1px solid var(--line)", padding: "9px 16px", borderRadius: 2 }}
          >
            Open the repo
          </a>
        </div>

        <p className="note" style={{ marginTop: 14 }}>
          This only confirms the star count went up. It cannot tell who starred, because that would need
          your GitHub sign-in, and the app does not ask for it.
        </p>
      </div>
    </div>
  );
}
