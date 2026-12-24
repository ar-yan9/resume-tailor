import type { ProfileData } from "../types";

interface Props {
  document: ProfileData;
  template?: string;
}

function range(start: string, end: string): string {
  if (start && end) return `${start} – ${end}`;
  return start || end;
}

export default function ResumePreview({ document, template = "classic" }: Props) {
  const contact = document.contact;
  const contactBits = [contact.email, contact.phone, contact.location]
    .concat((contact.links ?? []).map((link) => link.url))
    .filter(Boolean);

  return (
    <article className={`preview ${template}`} data-testid="resume-preview">
      {contact.name && <h1>{contact.name}</h1>}
      {contact.headline && <div>{contact.headline}</div>}
      {contactBits.length > 0 && <div className="contact">{contactBits.join("  |  ")}</div>}

      {document.summary && (
        <>
          <h2>Summary</h2>
          <p>{document.summary}</p>
        </>
      )}

      {document.skills.length > 0 && (
        <>
          <h2>Skills</h2>
          <p>{document.skills.join(", ")}</p>
        </>
      )}

      {document.experience.length > 0 && (
        <>
          <h2>Experience</h2>
          {document.experience.map((entry, index) => (
            <div className="entry" key={`${entry.title}-${index}`}>
              <div className="entry-head">
                <span>{[entry.title, entry.org].filter(Boolean).join(" — ")}</span>
                <span className="entry-meta">{range(entry.start, entry.end)}</span>
              </div>
              {entry.location && <div className="entry-meta">{entry.location}</div>}
              {entry.bullets.length > 0 && (
                <ul>
                  {entry.bullets.map((bullet, bulletIndex) => (
                    <li key={bulletIndex}>{bullet}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </>
      )}

      {document.projects.length > 0 && (
        <>
          <h2>Projects</h2>
          {document.projects.map((project, index) => (
            <div className="entry" key={`${project.name}-${index}`}>
              <div className="entry-head">
                <span>{project.name}</span>
                {project.link && <span className="entry-meta">{project.link}</span>}
              </div>
              {project.stack.length > 0 && <div className="entry-meta">{project.stack.join(" · ")}</div>}
              {project.bullets.length > 0 && (
                <ul>
                  {project.bullets.map((bullet, bulletIndex) => (
                    <li key={bulletIndex}>{bullet}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </>
      )}

      {document.education.length > 0 && (
        <>
          <h2>Education</h2>
          {document.education.map((entry, index) => (
            <div className="entry" key={`${entry.degree}-${index}`}>
              <div className="entry-head">
                <span>{[entry.degree, entry.org].filter(Boolean).join(" — ")}</span>
                <span className="entry-meta">{range(entry.start, entry.end)}</span>
              </div>
              {entry.details && <div className="entry-meta">{entry.details}</div>}
            </div>
          ))}
        </>
      )}

      {document.certifications.length > 0 && (
        <>
          <h2>Certifications</h2>
          <ul>
            {document.certifications.map((entry, index) => (
              <li key={`${entry.title}-${index}`}>
                {[entry.title, entry.issuer, entry.date].filter(Boolean).join(" — ")}
                {entry.credential_id ? ` (ID: ${entry.credential_id})` : ""}
                {entry.url ? ` · ${entry.url}` : ""}
              </li>
            ))}
          </ul>
        </>
      )}

      {document.languages.length > 0 && (
        <>
          <h2>Languages</h2>
          <p>{document.languages.join(", ")}</p>
        </>
      )}
    </article>
  );
}
