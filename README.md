# GradePilot

An independent academic planning project for VTU students, initially targeting the 2022 AIML scheme. Not affiliated with VTU.

## Repository structure

- `backend/` — tested local FastAPI/SQLite MVP with PDF import, GPA calculations, target planner, backlog flags and manual reminders. Includes its original basic UI and API/database specification.
- `frontend/` — separate 17-screen responsive UI prototype with sample data, light/dark themes, revised navigation and partial English/Kannada localization. Not connected to the API yet.

## Run locally

Backend (Windows PowerShell):

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Run backend tests using `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

Frontend preview, from the repository root:

```powershell
py -3 -m http.server 8080 --bind 127.0.0.1 --directory frontend
```

Open http://127.0.0.1:8080. Use sample data only.

## Status and safety

This is development-stage source code, not a production release. Frontend–backend integration, comprehensive syllabus validation, authorized live result access, real authentication, notifications, full localization and mobile/production testing are pending. The backend is single-user and loopback-only; do not expose it publicly. Never commit student result PDFs, databases, USNs, credentials or CAPTCHA answers. Live automated VTU access requires official authorization; no CAPTCHA bypass is implemented.

See [backend documentation](backend/README.md) and [technical specification](backend/docs/SPEC.md).
