import type {
  AdminOverview,
  Application,
  BuildResult,
  CertificateDraft,
  Gaps,
  JdAnalysis,
  Meta,
  ProfileData,
  ProjectDraft,
  User,
  VersionDetail,
  VersionRow,
} from "./types";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : "Request failed");
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    credentials: "include",
    headers: init.body instanceof FormData ? {} : { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    let detail: unknown = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail ?? body;
    } catch {
      /* keep the status text */
    }
    throw new ApiError(response.status, detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  me: () => request<User>("/api/auth/me"),
  login: (email: string, password: string) =>
    request<User>("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  signup: (email: string, password: string, name: string) =>
    request<User>("/api/auth/signup", { method: "POST", body: JSON.stringify({ email, password, name }) }),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),

  getProfile: () => request<{ data: ProfileData; updated_at: string | null }>("/api/profile"),
  saveProfile: (data: ProfileData) =>
    request<{ data: ProfileData }>("/api/profile", { method: "PUT", body: JSON.stringify(data) }),

  analyse: (jd_text: string) =>
    request<{ analysis: JdAnalysis; gaps: Gaps }>("/api/applications/analyse", {
      method: "POST",
      body: JSON.stringify({ company: "", role_title: "", jd_text }),
    }),
  createApplication: (company: string, role_title: string, jd_text: string) =>
    request<Application>("/api/applications", {
      method: "POST",
      body: JSON.stringify({ company, role_title, jd_text }),
    }),
  listApplications: () => request<Application[]>("/api/applications"),

  build: (application_id: number | null, template: string) =>
    request<BuildResult>("/api/build", {
      method: "POST",
      body: JSON.stringify({ application_id, template }),
    }),
  bulletSuggestions: (bullets: string[]) =>
    request<{ suggestions: { original: string; suggestion: string; reasons: string[]; needs_metric: boolean }[] }>(
      "/api/build/bullets",
      { method: "POST", body: JSON.stringify({ bullets }) },
    ),
  coverLetter: (application_id: number | null) =>
    request<{ text: string }>("/api/build/cover-letter", {
      method: "POST",
      body: JSON.stringify({ application_id }),
    }),

  saveVersion: (payload: {
    application_id: number | null;
    label: string;
    template: string;
    document: ProfileData;
    score: number;
    breakdown: Record<string, unknown>;
  }) => request<VersionRow>("/api/versions", { method: "POST", body: JSON.stringify(payload) }),
  listVersions: () => request<VersionRow[]>("/api/versions"),
  getVersion: (id: number) => request<VersionDetail>(`/api/versions/${id}`),
  deleteVersion: (id: number) => request<{ ok: boolean }>(`/api/versions/${id}`, { method: "DELETE" }),

  meta: () => request<Meta>("/api/meta"),
  starGateState: () =>
    request<{ repo: string; baseline: number | null; unlocked: boolean; required: boolean; unavailable: boolean; note: string }>(
      "/api/meta/star-gate",
    ),
  starGateCheck: () =>
    request<{ passed: boolean; baseline: number | null; current: number | null; reason?: string; note: string }>(
      "/api/meta/star-gate/check",
      { method: "POST" },
    ),
  stars: () => request<{ repo: string; stars: number | null }>("/api/meta/stars"),
  adminOverview: () => request<AdminOverview>("/api/admin/overview"),

  importResume: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ draft: ProfileData; warnings: string[] }>("/api/import/resume", {
      method: "POST",
      body: form,
    });
  },
  importCertificate: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<CertificateDraft>("/api/import/certificate", { method: "POST", body: form });
  },
  importProject: (reference: string) =>
    request<ProjectDraft>("/api/import/project", {
      method: "POST",
      body: JSON.stringify({ reference }),
    }),

  async download(format: "pdf" | "docx" | "txt", payload: Record<string, unknown>): Promise<void> {
    const response = await fetch(`/api/export/${format}`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      let detail: unknown = response.statusText;
      try {
        const body = await response.json();
        detail = body.detail ?? body;
      } catch {
        /* keep status text */
      }
      throw new ApiError(response.status, detail);
    }
    const blob = await response.blob();
    const disposition = response.headers.get("content-disposition") ?? "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `resume.${format}`;
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  },
};
