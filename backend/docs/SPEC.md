# Engineering specification — GradePilot v0.1

## Product requirements

Students import prior academic results, view credit-weighted SGPA and CGPA, identify failed courses, retain repeated attempts, plan a target CGPA, generate subject targets, and create reminders with official circular links. VTU is the first adapter; each future university must provide its own grading rules, academic calendar, course catalog and permitted import mechanism. The current pilot supports a single local student and a limited VTU 2022 AIML curriculum.

## Architecture

Browser dashboard (HTML/CSS/JavaScript) -> FastAPI JSON/multipart API -> parsing/calculation modules -> SQLite. The catalog supplies credit mappings. University result portal is external; student visits it and completes required verification normally.

Files: app.py (HTTP layer, DB, local guards), engine.py (parser, marks checks, GPA, grade planner), catalog.py (official reference URLs, pilot credit mapping and portal registry), static/ (responsive dashboard), tests/ (synthetic test suite).

## Database

| Table | Columns and constraints |
|---|---|
| profile | singleton PK constrained to 1; USN |
| attempts | id PK, semester, canonical course code, session, published date, JSON result payload; unique semester/canonical/session/published |
| reminders | id PK, title, due ISO date, official source URL, subject code, done |

Each import transaction is atomic. Exact repeat imports are idempotent; conflicting same-key records are rejected. Repeated attempts remain in history and require review rather than silently choosing official GPA treatment. No student enrollment proof or university signatures are claimed.

## API contract

State-changing calls require X-GradePilot-Local: 1 and same-origin requests when Origin is present. Run only on loopback. JSON validation errors are 422.

| Method | Route | Body / purpose |
|---|---|---|
| GET | / | dashboard |
| GET | /api/state | masked profile, latest results, summary, backlog flags, reminders, sources |
| POST | /api/import | multipart files, 1–8 PDFs, each <=5 MB; returns inserted/parsed counts |
| GET | /api/history | all imported attempts |
| POST | /api/plan | target (0–10), future_credits integer list; returns required weighted future average and maximum CGPA |
| POST | /api/subject-plan | target, subjects [{code,credits}]; returns credit-weighted grade/percentage combination |
| POST | /api/reminders | title, due, source official HTTPS URL, optional subject; creates local reminder |
| POST | /api/reminders/{id}/complete | mark completed |
| DELETE | /api/profile | clear local academic records and reminders |

## Rules

- GPA is weighted by the number of credits. VTU 2022 grading thresholds: 90/80/70/60/55/50/40 map to 10/9/8/7/6/5/4; below 40 maps to 0. Non-credit courses contribute zero points and zero credits. Use imported status rather than total marks alone for pass/fail.
- Current supported expected semester credits: 20, 20, 21, 19.
- GPA is provisional; incomplete, noncontiguous, unknown-credit and repeat-course histories require reconciliation. A single-semester SGPA is shown only when imported passing records have the expected credit total.
- GPA target computed from full credit points. Subject planner uses discrete grade points, minimizing excess credit points and then balancing grade points. It does not optimize study hours or enforce separate component pass limits.
- Curriculum alias BCS358C -> BCSL358C inferred from matching course title and position; needs confirmation before release. The catalog is a limited pilot, not comprehensive.
- PDF parser handles the observed text-based VTU result layout, including wrapped dates and names. Scanned PDFs, different layouts and missing data may need review.

## Sources and evidence

- VTU first-year CSE scheme: https://vtu.ac.in/pdf/2022syll/csesch.pdf
- VTU AIML 2022 scheme: https://vtu.ac.in/pdf/2022_3to8/38aimlsch.pdf
- VTU 2022 regulations: https://vtu.ac.in/wp-content/uploads/2023/05/Regulations-Clr-BE-BTECH-2022-611-02052023.pdf
- Exam circulars: https://vtu.ac.in/en/category/examination/
- Timetables: https://vtu.ac.in/category/time-table/
- Academic calendar: https://vtu.ac.in/academic-calendar/
- Terms: https://vtu.ac.in/en/privacy-policy-and-terms-of-use/
- Historical result links in catalog were discovered through public references; first four confirmed accessible by the pilot student. Summer 2025 remains unverified. No access authorization was established.

## Integration decision gate

Use an official university API, written authorization, or other officially supported method for live access. Ask VTU about scope, rate limits, retention, allowed user-assisted verification flows and permission to reuse records. Do not bypass CAPTCHA, relay credentials or enumerate USNs. Integrate only after permission and tests. Until then, keep official portal links plus PDF upload.

## UI/UX

Responsive, minimalist dashboard with overview metrics, semester progress bars, historical portal links, PDF upload, academic record table with semester filter, attempt history, planner, subject target form, backlog list, reminders, and source links. No invented results. Empty states display until student data is imported. Personal identifier is masked.

## Production backlog / release gates

1. Establish authorized VTU integration and verify historical portal forms and access.
2. Complete versioned course catalog including actual credit rules for years 3–4, electives and amendments; verify inferred alias.
3. Build configurable admission/year/semester timeline and university adapters; handle lateral entry and academic delays.
4. Implement clearance adjudication and revaluation rules with official evidence; test with consented anonymized fixtures.
5. Add full account verification, authorization, encryption, secure retention/deletion, threat model, automated security tests and audit controls; migrate to PostgreSQL.
6. Build permission-compliant centralized announcement monitoring, revision matching, delivery worker, opt-in push/email, retries and deduplication.
7. Verify full browser UI, accessibility and mobile testing. Validate calculated GPA against official grade cards. Pilot with consenting VTU students.
8. Deploy after security and accuracy gates pass; expand to more universities only with validated rules and data sources.

No external service is contacted automatically by this local MVP.
