import { useState } from "react";

const KEY = "resume-tailor-star-prompt-dismissed";

export function starPromptDismissed(): boolean {
  try {
    return window.localStorage.getItem(KEY) === "1";
  } catch {
    return false;
  }
}

interface Props {
  repo: string;
  onDismiss: () => void;
}

export default function StarPromptCard({ repo, onDismiss }: Props) {
  const [leaving, setLeaving] = useState(false);

  const dismiss = () => {
    try {
      window.localStorage.setItem(KEY, "1");
    } catch {
      /* private mode: the card simply comes back next time */
    }
    setLeaving(true);
    onDismiss();
  };

  if (leaving) return null;

  return (
    <section className="card" data-testid="star-prompt">
      <div className="card-head">
        <h3>Was this useful?</h3>
        <button type="button" className="link" onClick={dismiss}>
          Dismiss
        </button>
      </div>
      <p className="muted" style={{ fontSize: 13.5 }}>
        If Resume Tailor helped, a star on GitHub helps other people find it. It is optional:
        nothing here is locked behind it.
      </p>
      <a href={`https://github.com/${repo}`} target="_blank" rel="noreferrer">
        Star on GitHub →
      </a>
    </section>
  );
}
