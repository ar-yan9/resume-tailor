import { useEffect, useState } from "react";
import { api, ApiError } from "../api";
import ImportPanel from "../components/ImportPanel";
import JobPanel from "../components/JobPanel";
import ProfileForm from "../components/ProfileForm";
import ResumePreview from "../components/ResumePreview";
import ScorePanel from "../components/ScorePanel";
import StarGateModal from "../components/StarGateModal";
import type { Application, BuildResult, ProfileData } from "../types";

interface Props {
  profile: ProfileData;
  setProfile: (next: ProfileData) => void;
  application: Application | null;
  setApplication: (next: Application | null) => void;
  build: BuildResult | null;
  setBuild: (next: BuildResult | null) => void;
  template: string;
  setTemplate: (next: string) => void;
}

const STEPS = [
  { key: "job", label: "1 · Job" },
  { key: "you", label: "2 · You" },
  { key: "score", label: "3 · Build and score" },
  { key: "export", label: "4 · Download" },
];

export default function Builder({
  profile,
  setProfile,
  application,
  setApplication,
  build,
  setBuild,
  template,
  setTemplate,
}: Props) {
  const [step, setStep] = useState("job");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [coverLetter, setCoverLetter] = useState("");
  const [savedProfile, setSavedProfile] = useState(false);
  const [gate, setGate] = useState<{
    open: boolean;
    repo: string;
    baseline: number | null;
    retry: () => void;
  }>({ open: false, repo: "ar-yan9/resume-tailor", baseline: null, retry: () => {} });

  const handleStarGate = (err: unknown, retry: () => void) => {
    if (err instanceof ApiError && err.status === 403) {
      const detail = err.detail as { code?: string; repo?: string; baseline?: number | null };
      if (detail?.code === "star_gate") {
        setGate({ open: true, repo: detail.repo ?? "ar-yan9/resume-tailor", baseline: detail.baseline ?? null, retry });
        return true;
      }
    }
    return false;
  };

  useEffect(() => {
    if (step === "export" && !build) setStep("score");
  }, [step, build]);

  const saveProfile = async () => {
    setBusy(true);
    setMessage("");
    try {
      await api.saveProfile(profile);
      setSavedProfile(true);
      setMessage("Profile saved to your account.");
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not save the profile");
    } finally {
      setBusy(false);
    }
  };

  const runBuild = async () => {
    setBusy(true);
    setMessage("");
    try {
      const result = await api.build(application?.id ?? null, template);
      setBuild(result);
      setStep("score");
    } catch (err) {
      if (handleStarGate(err, runBuild)) return;
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not build the resume");
    } finally {
      setBusy(false);
    }
  };

  const exportAs = async (format: "pdf" | "docx" | "txt") => {
    if (!build) return;
    setBusy(true);
    setMessage("");
    try {
      await api.download(format, {
        document: build.document,
        application_id: application?.id ?? null,
        template,
      });
      setMessage(`Downloaded the ${format.toUpperCase()}.`);
    } catch (err) {
      if (handleStarGate(err, () => exportAs(format))) return;
      if (err instanceof ApiError && err.status === 409) {
        const detail = err.detail as { message?: string };
        setMessage(detail?.message ?? "The score dropped below the gate. Rebuild and try again.");
      } else {
        setMessage(err instanceof ApiError ? String(err.detail) : "Download failed");
      }
    } finally {
      setBusy(false);
    }
  };

  const saveVersion = async () => {
    if (!build) return;
    setBusy(true);
    try {
      await api.saveVersion({
        application_id: application?.id ?? null,
        label: `${application?.company || "Untitled"} — ${application?.role_title || "role"}`,
        template,
        document: build.document,
        score: build.score,
        breakdown: Object.fromEntries(build.breakdown.map((item) => [item.key, item.score])),
      });
      setMessage("Version saved. Open Saved versions to bring it back later.");
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not save the version");
    } finally {
      setBusy(false);
    }
  };

  const makeCoverLetter = async () => {
    setBusy(true);
    try {
      const result = await api.coverLetter(application?.id ?? null);
      setCoverLetter(result.text);
    } catch (err) {
      setMessage(err instanceof ApiError ? String(err.detail) : "Could not build the cover letter");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "baseline" }}>
        <div>
          <h1>Build a resume for one job</h1>
          <p className="muted">
            Paste the posting, confirm your details, then build. Nothing you did not confirm goes into
            the resume.
          </p>
        </div>
      </div>

      <ul className="steps">
        {STEPS.map((item) => (
          <li
            key={item.key}
            data-active={step === item.key}
            data-done={item.key === "job" ? !!application : undefined}
            onClick={() => setStep(item.key)}
          >
            {item.label}
          </li>
        ))}
      </ul>

      {message && <div className="banner soft">{message}</div>}

      <StarGateModal
        open={gate.open}
        repo={gate.repo}
        baseline={gate.baseline}
        onClose={() => setGate({ ...gate, open: false })}
        onPassed={() => {
          setGate({ ...gate, open: false });
          gate.retry();
        }}
      />

      {step === "job" && (
        <JobPanel
          initial={application}
          onSaved={(saved) => {
            setApplication(saved);
            setStep("you");
          }}
        />
      )}

      {step === "you" && (
        <div className="split">
          <div className="stack">
            <ImportPanel profile={profile} onMerge={setProfile} />
            <ProfileForm value={profile} onChange={setProfile} />
            <div className="actions">
              <button type="button" onClick={saveProfile} disabled={busy}>
                Save profile
              </button>
              <button type="button" className="ghost" onClick={() => setStep("score")}>
                Next: build
              </button>
            </div>
            {savedProfile && <p className="note">Saved. It stays on your account.</p>}
          </div>
          <div>
            <span className="label">Preview</span>
            <ResumePreview document={profile} template={template} />
          </div>
        </div>
      )}

      {step === "score" && (
        <div className="split">
          <ScorePanel
            build={build}
            template={template}
            onTemplate={setTemplate}
            onBuild={runBuild}
            onExport={exportAs}
            onSaveVersion={saveVersion}
            onCoverLetter={makeCoverLetter}
            busy={busy}
            message={message}
          />
          <div>
            <span className="label">Resume</span>
            {build ? (
              <ResumePreview document={build.document} template={template} />
            ) : (
              <div className="empty">
                Nothing built yet. {application ? "Press Build and score." : "Save a job first."}
              </div>
            )}
            {coverLetter && (
              <div className="card" style={{ marginTop: 16 }}>
                <div className="card-head">
                  <h3>Cover letter</h3>
                  <button
                    type="button"
                    className="ghost small"
                    onClick={() => {
                      const blob = new Blob([coverLetter], { type: "text/plain" });
                      const url = URL.createObjectURL(blob);
                      const anchor = document.createElement("a");
                      anchor.href = url;
                      anchor.download = "Cover_Letter.txt";
                      anchor.click();
                      URL.revokeObjectURL(url);
                    }}
                  >
                    Download
                  </button>
                </div>
                <pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit", fontSize: 13, margin: 0 }}>
                  {coverLetter}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}

      {step === "export" && build && (
        <div className="split">
          <ScorePanel
            build={build}
            template={template}
            onTemplate={setTemplate}
            onBuild={runBuild}
            onExport={exportAs}
            onSaveVersion={saveVersion}
            onCoverLetter={makeCoverLetter}
            busy={busy}
            message={message}
          />
          <div>
            <span className="label">Final resume</span>
            <ResumePreview document={build.document} template={template} />
          </div>
        </div>
      )}

      {step === "export" && !build && (
        <div className="empty">Build the resume first, then downloads open here.</div>
      )}

      <hr className="rule" />
      <p className="note">
        <strong>Nothing is invented.</strong> The app writes from what you typed, what you confirmed from
        an import, and the job description. It never adds experience, skills, dates or numbers you did
        not provide. Where a bullet needs a number, it asks you for one instead of guessing.
      </p>
      {!profile.contact.name && (
        <p className="note">
          Your profile is still empty. Start with an old resume in step 2, or fill the form by hand.

        </p>
      )}
    </div>
  );
}
