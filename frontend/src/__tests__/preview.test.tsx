import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import ResumePreview from "../components/ResumePreview";
import type { ProfileData } from "../types";
import { emptyProfile } from "../types";

const profile: ProfileData = {
  ...emptyProfile(),
  contact: {
    name: "Aryan Kumar",
    headline: "Backend Developer",
    email: "aryan@example.com",
    phone: "+91 63604 91151",
    location: "Bengaluru",
    links: [{ label: "GitHub", url: "https://github.com/ar-yan9" }],
  },
  summary: "Backend developer working in Python.",
  skills: ["Python", "FastAPI"],
  experience: [
    {
      title: "Intern",
      org: "Acme",
      location: "Remote",
      start: "Jul 2025",
      end: "Aug 2025",
      bullets: ["Built 3 APIs."],
    },
  ],
  certifications: [
    { title: "Tata Cyber", issuer: "Forage", date: "Jun 2025", credential_id: "ABC1", url: "" },
  ],
};

describe("ResumePreview", () => {
  it("renders every section that has content", () => {
    render(<ResumePreview document={profile} />);
    expect(screen.getByText("Aryan Kumar")).toBeInTheDocument();
    expect(screen.getByText("Summary")).toBeInTheDocument();
    expect(screen.getByText("Experience")).toBeInTheDocument();
    expect(screen.getByText("Certifications")).toBeInTheDocument();
    expect(screen.getByText(/Jul 2025 – Aug 2025/)).toBeInTheDocument();
    expect(screen.getByText(/ID: ABC1/)).toBeInTheDocument();
  });

  it("skips empty sections", () => {
    render(<ResumePreview document={emptyProfile()} />);
    expect(screen.queryByText("Skills")).not.toBeInTheDocument();
  });
});
