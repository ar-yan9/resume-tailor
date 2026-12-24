import { useState } from "react";
import type {
  CertificationItem,
  EducationItem,
  ExperienceItem,
  ProfileData,
  ProjectItem,
} from "../types";

interface Props {
  value: ProfileData;
  onChange: (next: ProfileData) => void;
}

const lines = (text: string) =>
  text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

export default function ProfileForm({ value, onChange }: Props) {
  const [skillDraft, setSkillDraft] = useState("");
  const [linksText, setLinksText] = useState(
    value.contact.links.map((link) => `${link.label} | ${link.url}`).join("\n"),
  );

  const patch = (partial: Partial<ProfileData>) => onChange({ ...value, ...partial });

  const setContact = (key: keyof ProfileData["contact"], next: string) =>
    patch({ contact: { ...value.contact, [key]: next } });

  const setList = <K extends "experience" | "projects" | "education" | "certifications">(
    key: K,
    index: number,
    entry: ProfileData[K][number],
  ) => {
    const copy = [...value[key]] as ProfileData[K];
    copy[index] = entry as never;
    patch({ [key]: copy } as Partial<ProfileData>);
  };

  const removeAt = (key: "experience" | "projects" | "education" | "certifications", index: number) => {
    const copy = [...value[key]];
    copy.splice(index, 1);
    patch({ [key]: copy } as Partial<ProfileData>);
  };

  const addSkill = () => {
    const name = skillDraft.trim();
    if (!name) return;
    if (!value.skills.includes(name)) patch({ skills: [...value.skills, name] });
    setSkillDraft("");
  };

  return (
    <div className="stack">
      <section className="card">
        <div className="card-head">
          <h3>Contact</h3>
          <span className="tag">Always in the header</span>
        </div>
        <div className="grid two">
          <label className="field">
            <span>Full name</span>
            <input value={value.contact.name} onChange={(event) => setContact("name", event.target.value)} />
          </label>
          <label className="field">
            <span>Headline</span>
            <input
              value={value.contact.headline}
              placeholder="Backend and Security Developer"
              onChange={(event) => setContact("headline", event.target.value)}
            />
          </label>
          <label className="field">
            <span>Email</span>
            <input value={value.contact.email} onChange={(event) => setContact("email", event.target.value)} />
          </label>
          <label className="field">
            <span>Phone</span>
            <input value={value.contact.phone} onChange={(event) => setContact("phone", event.target.value)} />
          </label>
          <label className="field">
            <span>Location</span>
            <input
              value={value.contact.location}
              onChange={(event) => setContact("location", event.target.value)}
            />
          </label>
          <label className="field">
            <span>Links (one per line, label | url)</span>
            <textarea
              value={linksText}
              placeholder="GitHub | https://github.com/you"
              style={{ minHeight: 64 }}
              onChange={(event) => setLinksText(event.target.value)}
              onBlur={() =>
                patch({
                  contact: {
                    ...value.contact,
                    links: lines(linksText).map((line) => {
                      const [label, url] = line.split("|").map((part) => part.trim());
                      return { label: label || "Link", url: url || label };
                    }),
                  },
                })
              }
            />
          </label>
        </div>
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Summary</h3>
          <span className="tag">2-3 lines</span>
        </div>
        <textarea
          value={value.summary}
          placeholder="What you do, in your own words. Nothing here is generated for you."
          onChange={(event) => patch({ summary: event.target.value })}
        />
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Skills</h3>
          <span className="tag">{value.skills.length} listed</span>
        </div>
        <div className="chips">
          {value.skills.map((skill) => (
            <span className="chip" key={skill}>
              {skill}
              <button
                type="button"
                aria-label={`Remove ${skill}`}
                onClick={() => patch({ skills: value.skills.filter((item) => item !== skill) })}
              >
                ×
              </button>
            </span>
          ))}
        </div>
        <div className="row" style={{ marginTop: 12 }}>
          <input
            value={skillDraft}
            placeholder="Add a skill and press Enter"
            style={{ maxWidth: 260 }}
            onChange={(event) => setSkillDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                addSkill();
              }
            }}
          />
          <button type="button" className="ghost small" onClick={addSkill}>
            Add
          </button>
        </div>
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Experience</h3>
          <button
            type="button"
            className="ghost small"
            onClick={() =>
              patch({
                experience: [
                  ...value.experience,
                  { title: "", org: "", location: "", start: "", end: "", bullets: [] } as ExperienceItem,
                ],
              })
            }
          >
            Add role
          </button>
        </div>
        {value.experience.length === 0 && <div className="empty">No roles yet. A fresher can skip this.</div>}
        {value.experience.map((entry, index) => (
          <details key={index} open={value.experience.length === 1}>
            <summary style={{ cursor: "pointer", marginBottom: 10 }}>
              {entry.title || "New role"} {entry.org ? `— ${entry.org}` : ""}
            </summary>
            <div className="grid two">
              <label className="field">
                <span>Title</span>
                <input value={entry.title} onChange={(event) => setList("experience", index, { ...entry, title: event.target.value })} />
              </label>
              <label className="field">
                <span>Organisation</span>
                <input value={entry.org} onChange={(event) => setList("experience", index, { ...entry, org: event.target.value })} />
              </label>
              <label className="field">
                <span>Start</span>
                <input value={entry.start} placeholder="Jul 2025" onChange={(event) => setList("experience", index, { ...entry, start: event.target.value })} />
              </label>
              <label className="field">
                <span>End</span>
                <input value={entry.end} placeholder="Present" onChange={(event) => setList("experience", index, { ...entry, end: event.target.value })} />
              </label>
            </div>
            <label className="field" style={{ marginTop: 10 }}>
              <span>Bullets (one per line)</span>
              <textarea
                value={entry.bullets.join("\n")}
                onChange={(event) => setList("experience", index, { ...entry, bullets: lines(event.target.value) })}
              />
            </label>
            <button type="button" className="link" onClick={() => removeAt("experience", index)}>
              Remove this role
            </button>
          </details>
        ))}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Projects</h3>
          <button
            type="button"
            className="ghost small"
            onClick={() =>
              patch({
                projects: [...value.projects, { name: "", link: "", stack: [], bullets: [] } as ProjectItem],
              })
            }
          >
            Add project
          </button>
        </div>
        {value.projects.map((entry, index) => (
          <details key={index}>
            <summary style={{ cursor: "pointer", marginBottom: 10 }}>{entry.name || "New project"}</summary>
            <div className="grid two">
              <label className="field">
                <span>Name</span>
                <input value={entry.name} onChange={(event) => setList("projects", index, { ...entry, name: event.target.value })} />
              </label>
              <label className="field">
                <span>Link</span>
                <input value={entry.link} onChange={(event) => setList("projects", index, { ...entry, link: event.target.value })} />
              </label>
              <label className="field">
                <span>Stack (comma separated)</span>
                <input
                  value={entry.stack.join(", ")}
                  onChange={(event) =>
                    setList("projects", index, {
                      ...entry,
                      stack: event.target.value.split(",").map((part) => part.trim()).filter(Boolean),
                    })
                  }
                />
              </label>
            </div>
            <label className="field" style={{ marginTop: 10 }}>
              <span>Bullets (one per line)</span>
              <textarea
                value={entry.bullets.join("\n")}
                onChange={(event) => setList("projects", index, { ...entry, bullets: lines(event.target.value) })}
              />
            </label>
            <button type="button" className="link" onClick={() => removeAt("projects", index)}>
              Remove this project
            </button>
          </details>
        ))}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Education</h3>
          <button
            type="button"
            className="ghost small"
            onClick={() =>
              patch({
                education: [
                  ...value.education,
                  { degree: "", org: "", start: "", end: "", details: "" } as EducationItem,
                ],
              })
            }
          >
            Add education
          </button>
        </div>
        {value.education.map((entry, index) => (
          <details key={index}>
            <summary style={{ cursor: "pointer", marginBottom: 10 }}>{entry.degree || "New entry"}</summary>
            <div className="grid two">
              <label className="field">
                <span>Degree</span>
                <input value={entry.degree} onChange={(event) => setList("education", index, { ...entry, degree: event.target.value })} />
              </label>
              <label className="field">
                <span>Institution</span>
                <input value={entry.org} onChange={(event) => setList("education", index, { ...entry, org: event.target.value })} />
              </label>
              <label className="field">
                <span>Start</span>
                <input value={entry.start} onChange={(event) => setList("education", index, { ...entry, start: event.target.value })} />
              </label>
              <label className="field">
                <span>End</span>
                <input value={entry.end} onChange={(event) => setList("education", index, { ...entry, end: event.target.value })} />
              </label>
            </div>
            <label className="field" style={{ marginTop: 10 }}>
              <span>Details</span>
              <input value={entry.details} placeholder="CGPA 8.16" onChange={(event) => setList("education", index, { ...entry, details: event.target.value })} />
            </label>
            <button type="button" className="link" onClick={() => removeAt("education", index)}>
              Remove this entry
            </button>
          </details>
        ))}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Certifications</h3>
          <button
            type="button"
            className="ghost small"
            onClick={() =>
              patch({
                certifications: [
                  ...value.certifications,
                  { title: "", issuer: "", date: "", credential_id: "", url: "" } as CertificationItem,
                ],
              })
            }
          >
            Add certification
          </button>
        </div>
        {value.certifications.map((entry, index) => (
          <details key={index}>
            <summary style={{ cursor: "pointer", marginBottom: 10 }}>{entry.title || "New certification"}</summary>
            <div className="grid two">
              <label className="field">
                <span>Title</span>
                <input value={entry.title} onChange={(event) => setList("certifications", index, { ...entry, title: event.target.value })} />
              </label>
              <label className="field">
                <span>Issuer</span>
                <input value={entry.issuer} onChange={(event) => setList("certifications", index, { ...entry, issuer: event.target.value })} />
              </label>
              <label className="field">
                <span>Date</span>
                <input value={entry.date} onChange={(event) => setList("certifications", index, { ...entry, date: event.target.value })} />
              </label>
              <label className="field">
                <span>Credential ID</span>
                <input value={entry.credential_id} onChange={(event) => setList("certifications", index, { ...entry, credential_id: event.target.value })} />
              </label>
              <label className="field">
                <span>Verify link</span>
                <input value={entry.url} onChange={(event) => setList("certifications", index, { ...entry, url: event.target.value })} />
              </label>
            </div>
            <button type="button" className="link" onClick={() => removeAt("certifications", index)}>
              Remove this certification
            </button>
          </details>
        ))}
      </section>

      <section className="card">
        <div className="card-head">
          <h3>Languages</h3>
        </div>
        <input
          value={value.languages.join(", ")}
          placeholder="English, Hindi"
          onChange={(event) =>
            patch({
              languages: event.target.value.split(",").map((part) => part.trim()).filter(Boolean),
            })
          }
        />
      </section>
    </div>
  );
}
