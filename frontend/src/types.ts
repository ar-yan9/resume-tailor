export type Role = "user" | "admin";

export interface User {
  id: number;
  email: string;
  name: string;
  role: Role;
}

export interface Link {
  label: string;
  url: string;
}

export interface Contact {
  name: string;
  headline: string;
  email: string;
  phone: string;
  location: string;
  links: Link[];
}

export interface ExperienceItem {
  title: string;
  org: string;
  location: string;
  start: string;
  end: string;
  bullets: string[];
}

export interface ProjectItem {
  name: string;
  link: string;
  stack: string[];
  bullets: string[];
}

export interface EducationItem {
  degree: string;
  org: string;
  start: string;
  end: string;
  details: string;
}

export interface CertificationItem {
  title: string;
  issuer: string;
  date: string;
  credential_id: string;
  url: string;
}

export interface ProfileData {
  contact: Contact;
  summary: string;
  skills: string[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  education: EducationItem[];
  certifications: CertificationItem[];
  languages: string[];
}

export interface KeywordItem {
  skill: string;
  weight: number;
  mentions: number;
}

export interface JdAnalysis {
  role_title: string;
  company: string;
  must_have: KeywordItem[];
  nice_to_have: KeywordItem[];
  other: KeywordItem[];
  years_experience: number | null;
  notes: string[];
}

export interface Gaps {
  missing_must: string[];
  missing_nice: string[];
  covered_must: string[];
}

export interface Application {
  id: number;
  company: string;
  role_title: string;
  jd_text: string;
  analysis: JdAnalysis;
  created_at: string;
  updated_at: string;
}

export interface ScoreItem {
  key: string;
  label: string;
  score: number;
  max_score: number;
  detail: string;
}

export interface BuildResult {
  document: ProfileData;
  score: number;
  threshold: number;
  breakdown: ScoreItem[];
  missing_keywords: string[];
  suggestions: string[];
}

export interface VersionRow {
  id: number;
  application_id: number | null;
  label: string;
  template: string;
  score: number;
  created_at: string;
}

export interface VersionDetail extends VersionRow {
  document: ProfileData;
  breakdown: Record<string, unknown>;
}

export interface CertificateDraft {
  title: string;
  issuer: string;
  date: string;
  credential_id: string;
  url: string;
  confidence: string;
  warnings: string[];
}

export interface ProjectDraft {
  name: string;
  description: string;
  link: string;
  stack: string[];
  bullets: string[];
  stars: number;
  warnings: string[];
}

export interface Meta {
  app_name: string;
  threshold: number;
  rubric: { key: string; label: string; max_score: number; description: string }[];
  repo: string;
  privacy: string;
}

export interface AdminOverview {
  users: {
    id: number;
    email: string;
    name: string;
    created_at: string;
    last_login_at: string | null;
    login_count: number;
    last_ip_hash: string | null;
    applications: number;
    versions: number;
  }[];
  totals: Record<string, number>;
  recent: { user_id: number | null; ip_hash: string; action: string; at: string }[];
}

export const emptyProfile = (): ProfileData => ({
  contact: { name: "", headline: "", email: "", phone: "", location: "", links: [] },
  summary: "",
  skills: [],
  experience: [],
  projects: [],
  education: [],
  certifications: [],
  languages: [],
});
