import re
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import fitz
from catalog import CATALOG, ALIASES, EXPECTED

def rounded(n): return float(Decimal(str(n)).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))
def grade(m):
    for low,g in [(90,10),(80,9),(70,8),(60,7),(55,6),(50,5),(40,4),(0,0)]:
        if m>=low:return g
    raise ValueError("Invalid marks")

ROW=re.compile(r"^\s*([A-Z][A-Z0-9]{5,10})\s+(.+?)\s{2,}(\d+)\s+(\d+)\s+(\d+)\s+([A-Z]{1,4})\s+(\d{4}-\d{2}-(?:\d{2})?)\s*$")
SEM=re.compile(r"Semester\s*:\s*([1-8])\b")
def parse_pdf(data):
    if len(data)>5_000_000 or not data.startswith(b"%PDF-"): raise ValueError("Expected a PDF under 5 MB")
    try:
        with fitz.open(stream=data,filetype="pdf") as doc:
            if doc.needs_pass or not 1<=len(doc)<=10: raise ValueError("Unlocked PDF of 1–10 pages required")
            t="\n".join(p.get_text(sort=True) for p in doc)
    except Exception as e: raise ValueError("PDF could not be read") from e
    return parse_text(t)
def parse_text(t):
    usn=re.search(r"University Seat Number\s*:?\s*([A-Z0-9]{8,15})\b",t)
    session=re.search(r"PROVISIONAL RESULTS OF\s+UG\s*/\s*PG\s+(.+?)\s+EXAMINATION",t,re.I)
    if not usn or not session: raise ValueError("Not a supported VTU result PDF; scanned or changed layout may need review")
    lines=t.splitlines(); out=[]; semester=None; current=None
    def flush():
        nonlocal current
        if current:
            try: date.fromisoformat(current["published"])
            except ValueError: raise ValueError("Incomplete result publication date")
            current["name"]=" ".join(current["name"].split())
            out.append(current);current=None
    for line in lines:
        sm=SEM.search(line)
        if sm: flush(); semester=int(sm[1]);continue
        m=ROW.match(line)
        if m:
            flush()
            if semester is None: raise ValueError("Missing semester heading")
            code,title,internal,external,total,status,pub=m.groups()
            i,e,tot=map(int,(internal,external,total))
            if not(0<=i<=100 and 0<=e<=100 and 0<=tot<=100 and i+e==tot): raise ValueError("Invalid marks total")
            if status not in {"P","F","A","AB","W","WH","DX","PP","NP","IC","AU"}: raise ValueError("Unknown result status: "+status)
            current=dict(semester=semester,code=code,canonical=ALIASES.get(code,code),name=title,internal=i,external=e,total=tot,status=status,published=pub,session=" ".join(session[1].split()),credits=CATALOG.get(semester,{}).get(code))
        elif current and line.strip():
            if "Nomenclature" in line or "Abbreviations" in line or "Subject" in line or any(ord(c)>127 for c in line):
                flush();continue
            if re.match(r"^\s*[A-Z][A-Z0-9]{5,10}\s{2,}",line) and re.search(r"\d+\s+\d+\s+\d+",line):
                raise ValueError("Unparsed result row; manual review needed")
            continuation=line.strip()
            if current["published"].endswith("-"):
                d=re.search(r"(?:^|\s)(\d{2})\s*$",continuation)
                if d: current["published"]+=d[1];continuation=continuation[:d.start()].strip()
            if continuation: current["name"]+=" "+continuation
    flush()
    if not out:raise ValueError("No supported result rows")
    keys=[(r["semester"],r["canonical"]) for r in out]
    if len(keys)!=len(set(keys)): raise ValueError("Duplicate courses in one import")
    return {"usn":usn[1],"rows":out}

def summarize(attempts):
    # latest evidence is shown; repeat/revaluation policies still require review.
    groups={}
    for row in attempts:groups.setdefault((row["semester"],row["canonical"]),[]).append(row)
    latest=[]; pending=[]; review=[]; repeats=[]
    for key,rs in groups.items():
        rs=sorted(rs,key=lambda r:(r["published"],r["id"]))
        r=rs[-1]; latest.append(r)
        if len(rs)>1: repeats.append(r["code"])
        if r["status"] in {"F","A","AB","DX","NP"}:pending.append(r)
        if r["status"] not in {"P","PP","F"} or r["credits"] is None:review.append(r["code"])
    semesters=[]; total_c=total_p=0
    for s in sorted({r["semester"] for r in latest}):
        rows=[r for r in latest if r["semester"]==s]
        complete=all(r["credits"] is not None and r["status"] in {"P","PP"} for r in rows)
        c=sum(r["credits"] or 0 for r in rows)
        complete=complete and EXPECTED.get(s)==c
        pts=sum((r["credits"] or 0)*grade(r["total"]) for r in rows if r["status"]=="P")
        semesters.append({"semester":s,"credits":c,"points":pts,"sgpa":rounded(pts/c) if complete and c else None,"complete":complete})
        if complete:total_c+=c;total_p+=pts
    # Never label an incomplete or non-contiguous transcript as a full CGPA.
    complete=bool(semesters) and [s["semester"] for s in semesters]==list(range(1,len(semesters)+1)) and all(s["complete"] for s in semesters) and not repeats
    return {"semesters":semesters,"credits":total_c,"points":total_p,"cgpa":rounded(total_p/total_c) if complete and total_c else None,"provisional":True,"backlogs":pending,"review":review,"repeat_review":repeats,"records":latest}
def target_plan(points,credits,future_credits,target):
    if not future_credits or any(type(c)!=int or c<=0 or c>40 for c in future_credits) or not 0<=target<=10 or not 0<=points<=credits*10: raise ValueError("Invalid target inputs")
    left=sum(future_credits)
    needed=(target*(credits+left)-points)/left
    max_cgpa=(points+10*left)/(credits+left)
    return {"required_average":rounded(max(0,needed)),"max_cgpa":rounded(max_cgpa),"achievable":needed<=10+1e-9,"remaining_credits":left,"targets":[rounded(max(0,needed)) for c in future_credits]}

def subject_plan(subjects,target):
    """Minimum weighted score >= target, with balanced grade points as tie-break."""
    from math import ceil
    if not 1<=len(subjects)<=15 or not 0<=target<=10:raise ValueError("Invalid semester plan")
    if len({s["code"] for s in subjects})!=len(subjects):raise ValueError("Duplicate subject")
    if any(type(s["credits"])!=int or not 1<=s["credits"]<=6 for s in subjects):raise ValueError("Credits must be 1–6")
    credits=sum(s["credits"] for s in subjects); threshold=ceil(target*credits-1e-9)
    bounds={4:40,5:50,6:55,7:60,8:70,9:80,10:90}
    dp={0:(0,[])}
    for s in subjects:
        nxt={}
        for pts,(cost,gs) in dp.items():
            for g in bounds:
                p=pts+g*s["credits"];c=cost+s["credits"]*(g-max(4,target))**2
                if p not in nxt or c<nxt[p][0]:nxt[p]=(c,gs+[g])
        dp=nxt
    p=min(x for x in dp if x>=threshold)
    return {"sgpa":rounded(p/credits),"credits":credits,"subjects":[{**s,"grade_points":g,"minimum_total_percent":bounds[g]} for s,g in zip(subjects,dp[p][1])]}
