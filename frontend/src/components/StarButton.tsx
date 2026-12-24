import { useEffect, useState } from "react";
import { api } from "../api";

export default function StarButton() {
  const [stars, setStars] = useState<number | null>(null);
  const [repo, setRepo] = useState("ar-yan9/resume-tailor");

  useEffect(() => {
    api
      .stars()
      .then((result) => {
        setStars(result.stars);
        if (result.repo) setRepo(result.repo);
      })
      .catch(() => setStars(null));
  }, []);

  return (
    <a
      className="ghost"
      href={`https://github.com/${repo}`}
      target="_blank"
      rel="noreferrer"
      style={{
        border: "1px solid var(--line)",
        borderRadius: 2,
        padding: "5px 10px",
        fontSize: 13,
        display: "inline-flex",
        gap: 8,
        alignItems: "center",
      }}
      aria-label="Star this project on GitHub"
    >
      <span aria-hidden="true">☆</span> Star on GitHub
      <span className="mono" style={{ color: "var(--muted)" }}>
        {stars === null ? "—" : stars}
      </span>
    </a>
  );
}
