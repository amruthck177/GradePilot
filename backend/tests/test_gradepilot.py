import os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import parse_text,parse_pdf,grade,summarize,target_plan
import app as gp
from fastapi.testclient import TestClient
import fitz

HEADER="VTU PROVISIONAL RESULTS OF UG / PG December-2024 / January-2025 EXAMINATION.\nUniversity Seat Number : 4XX24AI999\nStudent Name : Example Student\nSemester : 1\n"
ROWS=[("BMATS101",77),("BPHYS102",71),("BPOPS103",66),("BENGK106",72),("BKSKK107",84),("BIDTK158",75),("BESCK104C",63),("BETCK105E",55)]
def result_text(rows=ROWS,header=HEADER):
    return header+"\n".join(f"{code}  SAMPLE COURSE  {min(50,m)}  {m-min(50,m)}  {m}  P  2025-03-13" for code,m in rows)
def pdf(text):
    d=fitz.open();p=d.new_page();p.insert_text((30,40),text,fontsize=9,fontname="cour");raw=d.tobytes();d.close();return raw
def records(t=None):
    return [dict(r,id=i) for i,r in enumerate(parse_text(t or result_text())["rows"],1)]
class EngineTests(unittest.TestCase):
    def test_grade_boundaries(self):self.assertEqual([grade(x) for x in [39,40,49,50,54,55,59,60,69,70,79,80,89,90,100]],[0,4,4,5,5,6,6,7,7,8,8,9,9,10,10])
    def test_parse(self):self.assertEqual(len(records()),8)
    def test_points(self):self.assertEqual(summarize(records())["points"],149)
    def test_sgpa(self):self.assertEqual(summarize(records())["cgpa"],7.45)
    def test_bad_totals(self):
        with self.assertRaises(ValueError):parse_text(result_text().replace("50  27  77","50  27  78",1))
    def test_wrapped_date(self):self.assertEqual(records(result_text().replace("2025-03-13","2025-03-\n    13",1))[0]["published"],"2025-03-13")
    def test_unknown_credits(self):
        s=summarize(records(result_text().replace("BMATS101","ZZZZZZ101")));self.assertIsNone(s["cgpa"]);self.assertEqual(s["review"],["ZZZZZZ101"])
    def test_missing_rows(self):self.assertIsNone(summarize(records(result_text(ROWS[:-1])))["cgpa"])
    def test_failure(self):
        s=summarize(records(result_text().replace("77  P","77  F",1)));self.assertEqual(len(s["backlogs"]),1);self.assertIsNone(s["cgpa"])
    def test_repeat(self):
        a=records();a.append(dict(a[0],id=99,published="2025-08-19",session="Summer"));self.assertIsNone(summarize(a)["cgpa"])
    def test_zero_credit(self):
        a=records();a.append(dict(a[0],id=99,code="BPEK359",canonical="BPEK359",credits=0,total=100));self.assertEqual(summarize(a)["cgpa"],7.45)
    def test_target(self):self.assertEqual(target_plan(616,80,[20,20,20,20],8.5)["required_average"],9.3)
    def test_impossible(self):self.assertFalse(target_plan(616,80,[20,20,20,20],9)["achievable"])
    def test_subject_plan(self):
        from engine import subject_plan
        r=subject_plan([{"code":"A","credits":3},{"code":"B","credits":4}],8.5);self.assertGreaterEqual(r["sgpa"],8.5);self.assertEqual(r["credits"],7)
    def test_pdf(self):self.assertEqual(len(parse_pdf(pdf(result_text()))["rows"]),8)
    def test_non_pdf(self):
        with self.assertRaises(ValueError):parse_pdf(b"html")
class APITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();gp.DB=Path(self.temp.name)/"test.sqlite3";self.client=TestClient(gp.app);self.h={"X-GradePilot-Local":"1"}
    def tearDown(self):self.client.close();self.temp.cleanup()
    def upload(self,txt=None):return self.client.post("/api/import",files=[("files",("sample.pdf",pdf(txt or result_text()),"application/pdf"))],headers=self.h)
    def test_home(self):self.assertEqual(self.client.get("/").status_code,200)
    def test_import_and_state(self):
        self.assertEqual(self.upload().json()["inserted"],8);self.assertEqual(self.client.get("/api/state").json()["cgpa"],7.45)
    def test_duplicate(self):
        self.upload();self.assertEqual(self.upload().json()["inserted"],0)
    def test_mixed_profile(self):
        self.upload();self.assertEqual(self.upload(result_text().replace("4XX24AI999","4XX24AI998")).status_code,422)
    def test_reject_cross_origin(self):
        self.assertEqual(self.client.delete("/api/profile",headers={**self.h,"Origin":"https://example.com"}).status_code,403)
    def test_no_header(self):self.assertEqual(self.client.delete("/api/profile").status_code,403)
    def test_plan(self):
        self.upload();self.assertEqual(self.client.post("/api/plan",json={"target":8,"future_credits":[20]},headers=self.h).json()["required_average"],8.55)
    def test_subject_endpoint(self):
        r=self.client.post("/api/subject-plan",json={"target":9,"subjects":[{"code":"A","credits":4}]},headers=self.h);self.assertEqual(r.json()["subjects"][0]["minimum_total_percent"],80)
    def test_reminder(self):
        r=self.client.post("/api/reminders",json={"title":"Test","due":"2027-01-01","source":"https://vtu.ac.in/en/category/examination/"},headers=self.h);self.assertEqual(r.status_code,200)
        self.assertEqual(len(self.client.get("/api/state").json()["reminders"]),1)
    def test_bad_source(self):
        self.assertEqual(self.client.post("/api/reminders",json={"title":"Test","due":"2027-01-01","source":"https://vtu.ac.in.example.org/"},headers=self.h).status_code,422)
    def test_reset(self):
        self.upload();self.assertEqual(self.client.delete("/api/profile",headers=self.h).status_code,200);self.assertEqual(self.client.get("/api/state").json()["records"],[])
if __name__=="__main__":unittest.main()
