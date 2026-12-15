import json
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from api import app
from router import select, features, FEATURES
import benchmark as b
from evaluate import replay, compare


class Tests(unittest.TestCase):
    def test_constraints_and_ties(self):
        self.assertEqual(select([.8,.83],[1,5],[1,1]),0)
        self.assertEqual(select([.8,.9],[1,5],[1,2]),1)
        self.assertEqual(select([.8,.9],[1,5],[1,2],limit=1.1),0)
        self.assertIsNone(select([.8,.9],[1,5],[1,2],floor=.95))
        self.assertIsNone(select([.8,.9],[1,5],[1,2],limit=.1))

    def test_no_target_features(self):
        q=dict(db_id="financial",question="Count loans")
        self.assertEqual(features(q),features(dict(q,difficulty="hard",SQL="SELECT 1",correct=True)))
        self.assertEqual(len(features(q)),len(FEATURES))

    def test_read_only(self):
        for sql in ["DELETE FROM loan","ATTACH 'file' AS t","PRAGMA table_info(loan)"]:
            with self.assertRaises(ValueError):
                b.execute("financial",sql)

    def test_paired(self):
        rows=json.loads((b.OUT/"replay.json").read_text("utf8"))
        self.assertEqual(len(set(r["question_id"] for r in rows)),143)
        self.assertEqual(sum(r["source"]=="BIRD" for r in rows),55)
        for r in rows:
            self.assertEqual(len(r["answers"]),len(rows[0]["answers"]))
            result=replay(r,"Logistic")["model"]
            for a in r["answers"]:
                a.update(seconds=100,work=5,correct=False,error="hidden")
            self.assertEqual(replay(r,"Logistic")["model"],result)
        self.assertTrue(all(x["Served"]==143 for x in compare(rows)))

    def test_full_artifacts(self):
        import csv
        with (b.OUT/"predictions.csv").open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),715)
        self.assertEqual(len({(r["model"],r["question_id"]) for r in rows}),715)
        for row in rows:
            if row["input_tokens"]=="":
                self.assertIn("repeat limit",row["error"])
                self.assertEqual(float(row["work"]),float(row["predicted_work"]))

    def test_api(self):
        with TestClient(app) as client:
            self.assertEqual(len(client.get("/health").json()["databases"]),11)
            q=dict(db_id="financial",question="How many loans?",floor=0)
            self.assertTrue(client.post("/route",json=q).json()["model"])
            for method in ["Forest","LightGBM","XGBoost","Logistic"]:
                result=client.post("/route",json=dict(q,classifier=method,tolerance=.025)).json()
                self.assertEqual(result["classifier"],method)
                self.assertIn(result["model"],client.get("/health").json()["models"])
            self.assertEqual(client.post("/route",json=dict(q,classifier="bad")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,db_id="../bad")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,question=" ")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,floor=1.1)).status_code,422)
            with patch("api.b.generate") as mock:
                self.assertIsNone(client.post("/generate",json=dict(q,limit=.001)).json()["model"])
                mock.assert_not_called()

    def test_dashboard(self):
        page=AppTest.from_file(str(b.ROOT/"app.py"),default_timeout=60).run()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.tabs),5)
        page.radio[0].set_value("BIRD")
        page.slider[1].set_value(100)
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"55")
        page.radio[0].set_value("Controlled")
        page.slider[1].set_value(0)
        page.sidebar.selectbox[0].set_value("Forest")
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"0")


if __name__=="__main__":
    unittest.main()
