import { useEffect, useState } from "react";
import { api, ApiError } from "../api";
import type { AdminOverview } from "../types";

export default function Admin() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [denied, setDenied] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api
      .adminOverview()
      .then(setData)
      .catch((err) => {
        if (err instanceof ApiError && (err.status === 404 || err.status === 401)) setDenied(true);
        else setMessage(err instanceof ApiError ? String(err.detail) : "Could not load usage");
      });
  }, []);

  if (denied) {
    return (
      <div>
        <h1>Not found</h1>
        <p className="muted">There is no page here.</p>
      </div>
    );
  }

  return (
    <div>
      <h1>Usage</h1>
      <p className="muted">
        Owner only. IP addresses are stored as a keyed hash, never as the address itself, and this view
        is not reachable by any other account.
      </p>
      {message && <div className="banner soft">{message}</div>}

      {data && (
        <>
          <div className="card">
            <div className="grid three">
              <div>
                <span className="label">Accounts</span>
                <div className="score-number" style={{ fontSize: 30 }}>
                  {data.totals.users ?? 0}
                </div>
              </div>
              <div>
                <span className="label">Signed in today</span>
                <div className="score-number" style={{ fontSize: 30 }}>
                  {data.totals.active_today ?? 0}
                </div>
              </div>
              <div>
                <span className="label">Resumes saved</span>
                <div className="score-number" style={{ fontSize: 30 }}>
                  {data.totals.versions ?? 0}
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-head">
              <h3>Accounts</h3>
              <span className="tag">{data.users.length} total</span>
            </div>
            <table>
              <thead>
                <tr>
                  <th>Email</th>
                  <th>Name</th>
                  <th>Joined</th>
                  <th>Last sign-in</th>
                  <th>Logins</th>
                  <th>IP hash</th>
                  <th>Jobs</th>
                  <th>Versions</th>
                </tr>
              </thead>
              <tbody>
                {data.users.map((row) => (
                  <tr key={row.id}>
                    <td>{row.email}</td>
                    <td>{row.name || "—"}</td>
                    <td className="mono">{new Date(row.created_at).toLocaleDateString()}</td>
                    <td className="mono">
                      {row.last_login_at ? new Date(row.last_login_at).toLocaleString() : "—"}
                    </td>
                    <td className="mono">{row.login_count}</td>
                    <td className="mono">{row.last_ip_hash ?? "—"}</td>
                    <td className="mono">{row.applications}</td>
                    <td className="mono">{row.versions}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <div className="card-head">
              <h3>Recent activity</h3>
              <span className="tag">Last 50 events</span>
            </div>
            <table>
              <thead>
                <tr>
                  <th>When</th>
                  <th>Account</th>
                  <th>Action</th>
                  <th>IP hash</th>
                </tr>
              </thead>
              <tbody>
                {data.recent.map((row, index) => (
                  <tr key={`${row.at}-${index}`}>
                    <td className="mono">{new Date(row.at).toLocaleString()}</td>
                    <td className="mono">{row.user_id ?? "—"}</td>
                    <td>{row.action}</td>
                    <td className="mono">{row.ip_hash || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
