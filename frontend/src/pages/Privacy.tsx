import type { Meta } from "../types";

export default function Privacy({ meta }: { meta: Meta | null }) {
  return (
    <div>
      <h1>What is stored, in plain words</h1>
      <p className="muted">No third-party analytics, no ad trackers, no AI service reading your resume.</p>

      <div className="card">
        <h3>Your account</h3>
        <p>
          Your email, a hashed password (Argon2id, never the password itself) and the name you give us.
          Signing in sets a cookie that keeps you signed in for seven days.
        </p>
        <hr className="rule" />
        <h3>Your resume data</h3>
        <p>
          Everything you save: contact details, summary, skills, experience, projects, education,
          certifications, languages, the job descriptions you add, and each resume version you save.
          Deleting a version removes it from the database.
        </p>
        <hr className="rule" />
        <h3>Usage</h3>
        <p>
          Sign-ins, builds and downloads are recorded with a keyed hash of the IP address. The hash is
          one-way and cannot be turned back into an address without the server's secret. Only the owner
          account can see this usage page, and it is not linked from anywhere in the app.
        </p>
        <hr className="rule" />
        <h3>Imports</h3>
        <p>
          Uploaded files are read in memory to pull out text. They are not stored. GitHub repository
          details are fetched from GitHub's public API when you paste a link.
        </p>
        {meta && (
          <>
            <hr className="rule" />
            <p className="note">{meta.privacy}</p>
          </>
        )}
      </div>
    </div>
  );
}
