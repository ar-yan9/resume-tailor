# Resume Tailor

Build a resume for one specific job, from a job description you paste, using only facts you confirm.
It scores the result against a published checklist and keeps the download locked until the resume
clears 95.

**It is not an ATS.** No product can give you "the" ATS score, because every company runs different
software with different settings. What this app does instead is check the things that break parsing and
the things recruiters look for, show you each one, and hold the download until they are all right.

---

## What it does

| | Feature |
|---|---|
| 1 | **Job description parsing** into must-have and nice-to-have skills, with the gaps in your resume listed separately |
| 2 | **Old resume import** from PDF, DOCX or TXT (LinkedIn's PDF export included), parsed into sections and used to fill the form |
| 3 | **Certificate import** from a PDF or a photo/screenshot (jpg, png): issuer, title, date, credential ID and verify link read from the document with local OCR |
| 4 | **Project import** from a GitHub link: name, stack, description and draft bullets from the repository |
| 5 | **Bullet rewriting** that turns "Responsible for X" into a verb-first bullet, and asks you for a number instead of inventing one |
| 6 | **Keyword stuffing detection**, because repeating the job description hurts real parsers |
| 7 | **Three ATS-safe templates** (Classic, Compact, Modern), all single column, same data |
| 8 | **PDF, DOCX and plain text export**, named like `Kumar_Resume_Acme.pdf` |
| 9 | **Saved versions** per application, so an older resume can be reopened |
| 10 | **Truth guard**: imports arrive as drafts, nothing is saved until you confirm it, and no text is generated from a model |
| 11 | **Star button** in the header with the live star count, and a star gate after the first free resume |
| 12 | **Cover letter** built from the same confirmed facts |
| 13 | **Accounts** with a real database, so you come back to your own data |
| 14 | **Owner-only usage view**: accounts, sign-ins, and a keyed hash of the IP address. Never shown to users, never linked from the app |

## The rubric

The download is gated at **95/100**. The points, and why each one exists:

| Check | Points | Rule |
|---|---|---|
| Contact block | 8 | Name, email, phone, location, 2 points each |
| Standard headings | 8 | Summary, Skills, Experience/Projects, Education, Certifications |
| Single column | 6 | No side panels, text boxes or columns |
| Machine-readable text | 4 | Real text in the PDF, no tables or images of text |
| Job keyword coverage | 26 | Weighted: must-haves at 1.0, nice-to-haves at 0.35 |
| Bullets with numbers | 16 | Share of bullets containing a digit |
| Action verbs | 8 | Share of bullets starting with a verb |
| Dates | 10 | Every experience and education entry has a start and end |
| Length | 4 | 250-800 words, about one page |
| No keyword stuffing | 10 | Keyword repeats and density kept in normal range |

The server recomputes the score on every export, so the gate is not a disabled button on a page.

## The star gate

The first resume is free: one build and one download of it. After that, building or exporting opens a
popup that asks you to star the repository, then checks the star count with GitHub.

- The count from the moment the popup first appeared is remembered as the baseline; the check passes
  only when the count is higher.
- If GitHub is slow or rate limited the popup says "still checking" and lets you retry. Only that build
  is held; the rest of the app keeps working.
- The check proves the count went up, not who starred. Knowing the person would need their GitHub
  sign-in, so the app says that in one line and does not pretend to know who you are.
- The owner account is exempt, so the app can be demonstrated without starring it.

## Stack

- **Backend**: FastAPI, SQLAlchemy 2, SQLite locally and PostgreSQL in production, Argon2id password
  hashing, JWT session cookie, pypdf for PDF text, Tesseract through pytesseract for images,
  python-docx and reportlab for exports, httpx for the GitHub API. No model calls, no API keys, no
  network calls except GitHub's public API when you paste a repository link.
- **Frontend**: Vite, React, TypeScript, plain CSS. No UI framework and no chart library.
- **Tests**: pytest on the backend, Vitest and Testing Library on the frontend.

Chosen because it is a stack you can explain in an interview: HTTP, sessions, a relational schema,
parsing, and server-side rendering of documents.

## Run it locally

Backend:

OCR needs the Tesseract binary (the python wrapper is already in `requirements.txt`):

```bash
# Ubuntu / Debian
sudo apt-get install tesseract-ocr
# macOS
brew install tesseract
# Windows: install from https://github.com/UB-Mannheim/tesseract/wiki
```

Without it the app still runs; certificate images then return a clear message and the manual
four-field form instead of a guess.

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173, proxies /api to port 8000
```

One service instead of two (this is how it runs in production):

```bash
cd frontend && npm ci && npm run build
cd ../backend && uvicorn app.main:app --port 8000   # serves the built UI at http://localhost:8000
```

### Environment

Copy `.env.example` to `.env`:

```
ENVIRONMENT=development
SECRET_KEY=<32+ random characters>
IP_HASH_SECRET=<random characters>
DATABASE_URL=sqlite:///./resume_tailor.db
ADMIN_EMAIL=you@example.com
ADMIN_PASSWORD=<a long password>
COOKIE_SECURE=false
```

`ADMIN_EMAIL` and `ADMIN_PASSWORD` create or update the owner account on startup. Leave them empty and
the owner view does not exist at all. In production the app refuses to start with the development
secret or a default IP salt.

## Tests

```bash
cd backend && PYTHONPATH=. pytest        # 56 tests
cd frontend && npm test                  # 10 tests
cd frontend && npm run typecheck
```

Backend tests build real files: a valid PDF, a valid DOCX with a header, a PDF with no text layer (the
scanned case), UTF-8 and Windows-1252 text, and a generated certificate image that goes through OCR. They cover parsing, scoring, the export gate, account
isolation, the owner view returning 404 to everyone else, and the GitHub import against a stubbed
transport.

## Deploy (free tier)

A `Dockerfile` and `render.yaml` are included. On [Render](https://render.com) free tier:

1. New **Web Service** from this repo, Docker, free plan.
2. Set `SECRET_KEY`, `IP_HASH_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `COOKIE_SECURE=true`, and
   `ENVIRONMENT=production`.
3. Set `DATABASE_URL` to a free PostgreSQL instance (Neon or Supabase both work). Render's own free
   Postgres expires after 30 days; Neon's free plan does not.
4. Deploy. The container builds the frontend, then serves the API and the UI from one process.

Free instances sleep after inactivity, so the first request after a quiet spell takes 30-60 seconds.

## Data and privacy

- Passwords: Argon2id hashes only.
- Sessions: an HttpOnly cookie, signed with `SECRET_KEY`, seven days.
- IP addresses: stored only as a keyed HMAC-SHA256 hash, truncated to 24 hex characters. The raw
  address is never written to the database or the logs.
- Uploaded files: read in memory for text, not stored.
- No third-party analytics and no ad trackers. Nothing is sent to an AI service.
- The owner view (`/api/admin/overview`) requires the admin role and returns 404 to every other
  account, signed in or not.

## Layout

```
backend/
  app/
    main.py            FastAPI app, static hosting of the built UI, admin seeding
    models.py          users, profiles, applications, resume_versions, access_events
    routers/           auth, profile, applications, build, imports, versions, exports, admin, meta
    services/          jd_parse, resume_parse, certificate_parse, github_import,
                       build, rubric, bullets, stuffing, render_pdf/docx/txt, cover_letter
  tests/
frontend/
  src/
    pages/             Login, Builder, Versions, Admin, Privacy
    components/        ProfileForm, ImportPanel, JobPanel, ScorePanel, ResumePreview, StarButton
    api.ts             typed fetch wrapper
```

## Limits, stated plainly

- Keyword matching is literal against a curated vocabulary plus a small alias list. "RESTful services"
  and "REST APIs" are the same skill here; "built APIs" is not.
- Certificate images go through Tesseract on the server. OCR misreads things: the draft is marked
  "read with OCR" and every field is editable, and when the picture has no readable text the app says
  so and asks you to type the fields rather than guess.
- The cover letter is assembled from templates and your confirmed facts. It will not sound like a
  human wrote it from scratch, and it will not invent an achievement.
- The rubric measures the document, not the candidate. A 97 here means the resume is clean and
  well-tailored, not that you will get the interview.
