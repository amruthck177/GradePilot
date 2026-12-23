# GradePilot — VTU local MVP (v0.1)

A local student academic analyzer for the VTU 2022 AIML scheme, based on the four-semester proof of concept. No private result files, student IDs or prepopulated database are included.

## Run on Windows (PowerShell)

Extract the ZIP, open its gradepilot folder in Antigravity/VS Code and run:

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. The interactive API documentation is at /docs (the restrictive CSP may prevent its external Swagger assets from loading; see docs/SPEC.md for the local API contract).

Open the relevant VTU portal using the dashboard links, select the inner result link, complete verification on VTU, and save the result as a PDF. Upload your own result PDFs in GradePilot. Start with the first four semesters. Set target CGPA and remaining credits; use the subject planner separately for your desired SGPA.

## Test

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

## Scope and limitations

- Functional single-user local MVP with PDF import, provisional GPA, backlog flags, target planner, manual official-source reminders and all attempt history.
- The initial credit catalog covers the pilot's 2022 AIML result codes and some additional documented alternatives; it is not a complete VTU or all-university catalog.
- Unknown credits, incomplete semesters and repeat/revaluation history are flagged. Repeat-course grade selection is not yet implemented; GPA is withheld when these require review.
- Import from VTU is student-assisted. No CAPTCHA relay, automated portal login, scraping of protected student records or purported VTU approval.
- Current semester 5–8 credits in the planner are user-confirmed inputs, not officially verified future course selections.
- Subject target percentages are grade thresholds only; separate passing criteria must be met.
- Reminders are local and displayed when the app is open; there is no background official circular fetch or push delivery yet.
- This is not a hosted production system. Do not bind it to 0.0.0.0 or expose it publicly: there is no production account authentication, encrypted database or multi-user access isolation. SQLite stores structured marks on the computer. Delete them from the app if needed.
- Uploaded PDF files are not retained by the application. They are not cryptographically authenticated as university records.
- Backend and API tests passed. Browser UI rendering was not verified because the available Chromium executable could not start.

See docs/SPEC.md for the architecture, APIs, database and production roadmap.
