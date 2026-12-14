import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Use isolated temp SQLite database for test runs
_tmp_db = Path(tempfile.gettempdir()) / "wastewise_test.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"

from app.main import app  # noqa: E402


def _make_jpeg_bytes(color=(34, 139, 34)) -> bytes:
    img = Image.new("RGB", (64, 64), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


class WasteWiseBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_ctx = TestClient(app)
        cls.client = cls.client_ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_ctx.__exit__(None, None, None)

    def _login(self, email: str, password: str = "WasteWise@2026") -> dict:
        res = self.client.post("/api/v1/auth/login", json={"email": email, "password": password})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_01_health_and_seed_categories(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["app"], "WASTEWISE")

        cats = self.client.get("/api/v1/waste/categories").json()
        slugs = {c["slug"] for c in cats}
        self.assertTrue({"wet_waste", "dry_waste", "hazardous_household", "e_waste", "sanitary_waste", "special_waste"} <= slugs)

    def test_02_register_login_dpdp_export_and_delete(self):
        reg = self.client.post(
            "/api/v1/auth/register",
            json={
                "email": "testcitizen@wastewise.in",
                "password": "StrongPassword!2026",
                "full_name": "Test Citizen",
                "role": "citizen",
                "city": "Bengaluru",
                "pin_code": "560001",
                "dpdp_consent_given": True,
            },
        )
        self.assertEqual(reg.status_code, 201, reg.text)
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Cannot self-register as admin
        bad_reg = self.client.post(
            "/api/v1/auth/register",
            json={
                "email": "hackadmin@wastewise.in",
                "password": "StrongPassword!2026",
                "full_name": "Bad Actor",
                "role": "admin",
                "dpdp_consent_given": True,
            },
        )
        self.assertEqual(bad_reg.status_code, 403)

        # DPDP export
        exp = self.client.get("/api/v1/auth/export-data", headers=headers)
        self.assertEqual(exp.status_code, 200)
        self.assertIn("Digital Personal Data Protection Act, 2023", exp.json()["privacy_framework"])

        # DPDP delete account
        dele = self.client.delete("/api/v1/auth/account", headers=headers)
        self.assertEqual(dele.status_code, 200)

        # Deleted user cannot log in
        login_after = self.client.post(
            "/api/v1/auth/login",
            json={"email": "testcitizen@wastewise.in", "password": "StrongPassword!2026"},
        )
        self.assertEqual(login_after.status_code, 401)

    def test_03_ai_waste_scanner_and_feedback(self):
        login = self._login("citizen@wastewise.in")
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        img_bytes = _make_jpeg_bytes((40, 120, 220))
        res = self.client.post(
            "/api/v1/waste/scan",
            headers=headers,
            files={"file": ("plastic_water_bottle.jpg", img_bytes, "image/jpeg")},
            data={"city": "Bengaluru", "language": "en"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertEqual(body["items"][0]["category_slug"], "dry_waste")
        self.assertTrue(body["low_confidence_warning"])

        fb = self.client.post(
            f"/api/v1/waste/scan/{body['scan_id']}/feedback",
            headers=headers,
            json={"scan_item_id": body["items"][0]["id"], "is_accurate": True},
        )
        self.assertEqual(fb.status_code, 200)

    def test_04_rag_chat_assistant(self):
        res = self.client.post(
            "/api/v1/ai/chat",
            json={"message": "How should I dispose of batteries?", "language": "en", "city": "Bengaluru"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertIn("Do NOT open", body["reply"])
        self.assertGreaterEqual(len(body["sources"]), 1)

    def test_05_collection_municipal_and_collector_rbac_flow(self):
        citizen = self._login("citizen@wastewise.in")
        c_headers = {"Authorization": f"Bearer {citizen['access_token']}"}
        slots = self.client.get("/api/v1/collections/slots?city=Bengaluru").json()
        self.assertGreater(len(slots), 0)

        created = self.client.post(
            "/api/v1/collections",
            headers=c_headers,
            json={
                "slot_id": slots[0]["id"],
                "pickup_address": "12 MG Road, Indiranagar",
                "city": "Bengaluru",
                "pin_code": "560038",
                "items": [{"waste_category": "Recyclable materials", "estimated_quantity_kg": 6.5}],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        req_id = created.json()["id"]

        # Collector cannot access unassigned request
        collector = self._login("collector@wastewise.in")
        col_headers = {"Authorization": f"Bearer {collector['access_token']}"}
        unauth = self.client.post(f"/api/v1/collectors/assignments/{req_id}/accept", headers=col_headers)
        self.assertEqual(unauth.status_code, 403)

        # Municipal assigns collector
        muni = self._login("municipal@wastewise.in")
        m_headers = {"Authorization": f"Bearer {muni['access_token']}"}
        cols = self.client.get("/api/v1/admin/collectors", headers=m_headers).json()
        assign = self.client.post(
            f"/api/v1/admin/collections/{req_id}/assign",
            headers=m_headers,
            json={"collector_id": cols[0]["id"], "route_notes": "Morning dry waste route"},
        )
        self.assertEqual(assign.status_code, 200, assign.text)

        # Collector accepts & completes
        acc = self.client.post(f"/api/v1/collectors/assignments/{req_id}/accept", headers=col_headers)
        self.assertEqual(acc.status_code, 200)
        done = self.client.post(
            f"/api/v1/collectors/assignments/{req_id}/status",
            headers=col_headers,
            json={"new_status": "Completed", "note": "Picked up cleanly"},
        )
        self.assertEqual(done.status_code, 200)

        # Municipal analytics reflect real record
        analytics = self.client.get("/api/v1/analytics/municipal", headers=m_headers).json()
        self.assertGreaterEqual(analytics["collections"]["completed"], 1)

    def test_06_facilities_marketplace_reports_education_business(self):
        # Facilities by PIN & category
        facs = self.client.get("/api/v1/facilities?city=Bengaluru&category=e_waste").json()
        self.assertGreater(len(facs), 0)
        self.assertIsNone(facs[0]["contact_phone"])  # Never fabricated

        # Marketplace
        mkt = self.client.get("/api/v1/marketplace/listings").json()
        self.assertFalse(mkt["payment_processing_enabled"])
        self.assertGreater(len(mkt["listings"]), 0)

        # Education Quiz
        quizzes = self.client.get("/api/v1/education/quizzes").json()
        qz = quizzes[0]
        answers = {q["id"]: 0 for q in qz["questions"]}
        sub = self.client.post(f"/api/v1/education/quizzes/{qz['id']}/submit", json={"answers": answers})
        self.assertEqual(sub.status_code, 200)
        self.assertEqual(sub.json()["total_questions"], len(qz["questions"]))

        # Business PDF & CSV export
        biz = self._login("business@wastewise.in")
        b_headers = {"Authorization": f"Bearer {biz['access_token']}"}
        org = self.client.post(
            "/api/v1/business/organizations",
            headers=b_headers,
            json={"name": "EcoHeights Block A", "org_type": "apartment", "city": "Bengaluru", "pin_code": "560034"},
        ).json()
        rec = self.client.post(
            f"/api/v1/business/organizations/{org['id']}/records",
            headers=b_headers,
            json={
                "recorded_date": "2026-12-10",
                "waste_category": "wet_waste",
                "quantity_kg": 42.5,
                "segregation_compliant": True,
                "disposal_method": "composted",
            },
        )
        self.assertEqual(rec.status_code, 201)
        pdf = self.client.get(f"/api/v1/business/organizations/{org['id']}/export/pdf", headers=b_headers)
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF-1.4"))
        csv_res = self.client.get(f"/api/v1/business/organizations/{org['id']}/export/csv", headers=b_headers)
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn(b"42.5", csv_res.content)


if __name__ == "__main__":
    unittest.main(verbosity=2)
