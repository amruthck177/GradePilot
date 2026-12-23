"""Local-only single-user pilot. Do not expose this server to the internet."""
import os, sqlite3, json
from contextlib import contextmanager
from pathlib import Path
from datetime import date
from urllib.parse import urlparse
from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from engine import parse_pdf, summarize, target_plan
from catalog import PORTALS,SOURCES
ROOT=Path(__file__).parent
DB=Path(os.environ.get("GRADEPILOT_DB",str(ROOT/"data"/"gradepilot.sqlite3")))
app=FastAPI(title="GradePilot local pilot",version="0.1.0")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])
@app.middleware("http")
async def local_guard(request:Request,call_next):
    if request.method not in {"GET","HEAD","OPTIONS"}:
        origin=request.headers.get("origin")
        if request.headers.get("x-gradepilot-local")!="1" or (origin and urlparse(origin).netloc!=request.headers.get("host")):
            return JSONResponse({"detail":"Local request verification failed"},status_code=403)
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    return response

@contextmanager
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    con.executescript("""
      CREATE TABLE IF NOT EXISTS profile (singleton INTEGER PRIMARY KEY CHECK(singleton=1), usn TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, semester INTEGER NOT NULL, canonical TEXT NOT NULL, session TEXT NOT NULL, published TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(semester,canonical,session,published));
      CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT NOT NULL, source TEXT NOT NULL, subject TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0);
    """)
    try:
        with con: yield con
    finally: con.close()
def attempts(con):return [{"id":x["id"],**json.loads(x["payload"])} for x in con.execute("SELECT * FROM attempts")]
@app.get("/")
def index():return FileResponse(ROOT/"static"/"index.html")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
@app.get("/api/state")
def state():
    with connect() as c:
        p=c.execute("SELECT usn FROM profile").fetchone()
        reminders=[dict(r) for r in c.execute("SELECT * FROM reminders ORDER BY due")]
        for r in reminders:r["days"]=(date.fromisoformat(r["due"])-date.today()).days
        return {"profile": {"masked_usn":p["usn"][:3]+"••••"+p["usn"][-3:]} if p else None,**summarize(attempts(c)),"reminders":reminders,"portals":PORTALS,"sources":SOURCES,"integration":"student-assisted PDF import; no live portal connector"}
@app.post("/api/import")
async def import_pdfs(files:list[UploadFile]=File(...)):
    if not 1<=len(files)<=8:raise HTTPException(400,"Select 1–8 PDFs")
    try:
        parsed=[]
        for f in files:
            parsed.append(parse_pdf(await f.read(5_000_001)))
        ids={x["usn"] for x in parsed}
        if len(ids)!=1:raise ValueError("Results belong to different students")
        usn=ids.pop()
        with connect() as c:
            p=c.execute("SELECT usn FROM profile").fetchone()
            if p and p["usn"]!=usn:raise ValueError("This local profile belongs to a different student")
            c.execute("INSERT OR IGNORE INTO profile VALUES(1,?)",(usn,))
            inserted=0
            for x in parsed:
                for r in x["rows"]:
                    key=(r["semester"],r["canonical"],r["session"],r["published"])
                    old=c.execute("SELECT payload FROM attempts WHERE semester=? AND canonical=? AND session=? AND published=?",key).fetchone()
                    if old:
                        if json.loads(old["payload"])!=r:raise ValueError("Conflicting result for same session and publication date; review required")
                        continue
                    c.execute("INSERT INTO attempts(semester,canonical,session,published,payload) VALUES(?,?,?,?,?)",(*key,json.dumps(r)))
                    inserted+=1
        return {"inserted":inserted,"records":sum(len(x["rows"]) for x in parsed)}
    except ValueError as e:raise HTTPException(422,str(e)) from e
    finally:
        for f in files: await f.close()
class Plan(BaseModel):
    target:float=Field(ge=0,le=10)
    future_credits:list[int]=Field(min_length=1,max_length=8)
@app.post("/api/plan")
def plan(p:Plan):
    with connect() as c:s=summarize(attempts(c))
    if s["cgpa"] is None:raise HTTPException(422,"Complete contiguous results and resolve repeat-course review before planning")
    try:return target_plan(s["points"],s["credits"],p.future_credits,p.target)
    except ValueError as e:raise HTTPException(422,str(e))
class Reminder(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    due:date
    source:str=Field(max_length=300)
    subject:str=Field(default="",max_length=20)
@app.post("/api/reminders")
def add_reminder(r:Reminder):
    u=urlparse(r.source)
    if u.scheme!="https" or u.hostname!="vtu.ac.in" or u.username or u.password:raise HTTPException(422,"Use an official https://vtu.ac.in circular URL")
    with connect() as c:c.execute("INSERT INTO reminders(title,due,source,subject) VALUES(?,?,?,?)",(r.title,r.due.isoformat(),r.source,r.subject))
    return {"ok":True}
@app.post("/api/reminders/{id}/complete")
def complete_reminder(id:int):
    with connect() as c:
        if not c.execute("UPDATE reminders SET done=1 WHERE id=?",(id,)).rowcount:raise HTTPException(404,"Reminder not found")
    return {"ok":True}
@app.get("/api/history")
def history():
    with connect() as c:return {"attempts":attempts(c)}
@app.delete("/api/profile")
def reset():
    with connect() as c:
        for table in ("attempts","reminders","profile"):c.execute("DELETE FROM "+table)
    return {"ok":True}
from engine import subject_plan
class PlannedSubject(BaseModel):
    code:str=Field(min_length=1,max_length=30)
    credits:int=Field(ge=1,le=6)
class SubjectPlan(BaseModel):
    target:float=Field(ge=0,le=10)
    subjects:list[PlannedSubject]=Field(min_length=1,max_length=15)
@app.post("/api/subject-plan")
def subject_plan_endpoint(p:SubjectPlan):
    try:return subject_plan([s.model_dump() for s in p.subjects],p.target)
    except ValueError as e:raise HTTPException(422,str(e))
