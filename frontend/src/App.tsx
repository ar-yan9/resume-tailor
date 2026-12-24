import { useCallback, useEffect, useState } from "react";
import { Link, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api, ApiError } from "./api";
import StarButton from "./components/StarButton";
import Admin from "./pages/Admin";
import Builder from "./pages/Builder";
import Login from "./pages/Login";
import Privacy from "./pages/Privacy";
import Versions from "./pages/Versions";
import type { Application, BuildResult, Meta, ProfileData, User } from "./types";
import { emptyProfile } from "./types";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [profile, setProfile] = useState<ProfileData>(emptyProfile());
  const [application, setApplication] = useState<Application | null>(null);
  const [build, setBuild] = useState<BuildResult | null>(null);
  const [template, setTemplate] = useState("classic");
  const navigate = useNavigate();

  useEffect(() => {
    api.meta().then(setMeta).catch(() => setMeta(null));
    api
      .me()
      .then(async (me) => {
        setUser(me);
        const stored = await api.getProfile();
        setProfile({ ...emptyProfile(), ...stored.data });
      })
      .catch(() => setUser(null))
      .finally(() => setReady(true));
  }, []);

  const onSignedIn = useCallback(
    async (me: User) => {
      setUser(me);
      try {
        const stored = await api.getProfile();
        setProfile({ ...emptyProfile(), ...stored.data });
      } catch (err) {
        if (!(err instanceof ApiError)) throw err;
      }
      navigate("/");
    },
    [navigate],
  );

  const signOut = async () => {
    await api.logout();
    setUser(null);
    setProfile(emptyProfile());
    setApplication(null);
    setBuild(null);
    navigate("/login");
  };

  if (!ready) {
    return (
      <div className="shell">
        <p className="muted">Loading...</p>
      </div>
    );
  }

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Link to="/" className="wordmark">
            Resume Tailor <span>· ATS-safe resume builder</span>
          </Link>
          <nav className="nav">
            {user ? (
              <>
                <NavLink to="/" end>
                  Builder
                </NavLink>
                <NavLink to="/versions">Saved versions</NavLink>
                <NavLink to="/privacy">Privacy</NavLink>
                {user.role === "admin" && <NavLink to="/admin">Usage</NavLink>}
                <StarButton />
                <button type="button" className="link" onClick={signOut}>
                  Sign out
                </button>
              </>
            ) : (
              <>
                <NavLink to="/privacy">Privacy</NavLink>
                <StarButton />
                <NavLink to="/login">Sign in</NavLink>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="shell">
        <Routes>
          <Route
            path="/"
            element={
              user ? (
                <Builder
                  profile={profile}
                  setProfile={setProfile}
                  application={application}
                  setApplication={setApplication}
                  build={build}
                  setBuild={setBuild}
                  template={template}
                  setTemplate={setTemplate}
                />
              ) : (
                <Login onSignedIn={onSignedIn} />
              )
            }
          />
          <Route path="/login" element={<Login onSignedIn={onSignedIn} />} />
          <Route path="/versions" element={user ? <Versions /> : <Login onSignedIn={onSignedIn} />} />
          <Route path="/admin" element={user ? <Admin /> : <Login onSignedIn={onSignedIn} />} />
          <Route path="/privacy" element={<Privacy meta={meta} />} />
          <Route
            path="*"
            element={
              <div>
                <h1>Not found</h1>
                <p className="muted">There is no page here.</p>
              </div>
            }
          />
        </Routes>

        <footer className="site">
          <span>
            {meta?.app_name ?? "Resume Tailor"} · keyword overlap and a published rubric, not a real ATS
          </span>
          <Link to="/privacy">What is stored</Link>
          <a href="https://github.com/ar-yan9/resume-tailor" target="_blank" rel="noreferrer">
            Source
          </a>
        </footer>
      </main>
    </>
  );
}
