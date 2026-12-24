import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import ScorePanel from "../components/ScorePanel";
import type { BuildResult } from "../types";
import { emptyProfile } from "../types";

const build = (score: number): BuildResult => ({
  document: emptyProfile(),
  score,
  threshold: 95,
  breakdown: [
    { key: "contact_block", label: "Contact block", score: 8, max_score: 8, detail: "All four fields." },
    { key: "keyword_coverage", label: "Job keyword coverage", score: 20, max_score: 26, detail: "77% covered." },
  ],
  missing_keywords: ["Kubernetes"],
  suggestions: ["Add a real number to 2 more bullet(s)."],
});

const props = {
  template: "classic",
  onTemplate: vi.fn(),
  onBuild: vi.fn(),
  onExport: vi.fn(),
  onSaveVersion: vi.fn(),
  onCoverLetter: vi.fn(),
  busy: false,
  message: "",
};

describe("ScorePanel", () => {
  it("shows the score and the breakdown", () => {
    render(<ScorePanel {...props} build={build(88)} />);
    expect(screen.getByTestId("score")).toHaveTextContent("88");
    expect(screen.getByText("Job keyword coverage")).toBeInTheDocument();
    expect(screen.getByText("20.0 / 26")).toBeInTheDocument();
  });

  it("keeps downloads closed below the threshold", () => {
    render(<ScorePanel {...props} build={build(88)} />);
    expect(screen.getByTestId("gate-message")).toHaveTextContent(/Downloads open at 95/i);
    expect(screen.getByRole("button", { name: "PDF" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "DOCX" })).toBeDisabled();
  });

  it("opens downloads at the threshold", () => {
    render(<ScorePanel {...props} build={build(97)} />);
    expect(screen.queryByTestId("gate-message")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "PDF" })).toBeEnabled();
  });
});
