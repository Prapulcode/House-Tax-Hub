import os
import tempfile
import unittest

import database
import app as hth_app


class HouseTaxHubTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = os.path.join(self.tmp_dir.name, "test_hth.db")
        database.init_db()
        self.client = hth_app.app.test_client()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_end_to_end_flows(self):
        # 1. Home page
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

        # 2. Public lookup
        r = self.client.get("/api/lookup?q=GP-W1-101")
        self.assertEqual(r.status_code, 200)
        results = r.get_json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "Pending")

        # 3. Resident login -> pay -> vote -> receipt -> verify
        r = self.client.post(
            "/login",
            data={"identifier": "GP-W1-101", "password": "1234"},
            follow_redirects=True,
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Lakshmi Narayana", r.data)

        r = self.client.post("/api/resident/pay", json={"payment_mode": "UPI (QR)"})
        self.assertEqual(r.status_code, 200)
        receipt = r.get_json()["receipt"]

        r = self.client.post("/api/resident/vote", json={"project_id": 1})
        self.assertEqual(r.status_code, 200)

        r = self.client.get(f"/receipt/{receipt['receipt_no']}")
        self.assertEqual(r.status_code, 200)
        self.assertIn(receipt["verification_hash"].encode("utf-8"), r.data)

        # Public receipt verification (valid + invalid)
        r = self.client.post(
            "/api/verify-receipt",
            json={
                "receipt_no": receipt["receipt_no"],
                "verification_hash": receipt["verification_hash"],
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["valid"])

        r = self.client.post(
            "/api/verify-receipt",
            json={
                "receipt_no": receipt["receipt_no"],
                "verification_hash": "BADHASH123456789",
            },
        )
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.get_json()["valid"])

        # 4. Admin login -> dashboard -> add property -> update -> record payment -> field visit -> export csv
        self.client.get("/logout")
        r = self.client.post(
            "/login",
            data={"identifier": "admin", "password": "admin123"},
            follow_redirects=True,
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Ward GIS Parcel Map", r.data)

        r = self.client.post(
            "/api/admin/properties",
            json={
                "property_no": "GP-W1-199",
                "owner_name": "Test Citizen",
                "phone": "9999988888",
                "ward": 1,
                "street": "New Street",
                "address": "No. 99, New Street, Ward 1",
                "property_type": "Residential",
                "area_sqft": 1000,
                "due_date": "2026-12-31",
                "status": "Pending",
            },
        )
        self.assertEqual(r.status_code, 200)

        r = self.client.post(
            "/api/admin/record-payment",
            json={"property_no": "GP-W1-199", "payment_mode": "Panchayat Counter (Cash)"},
        )
        self.assertEqual(r.status_code, 200)

        r = self.client.post(
            "/api/admin/field-visit",
            json={
                "property_no": "GP-W3-301",
                "outcome": "Notice Delivered",
                "notes": "Verified",
            },
        )
        self.assertEqual(r.status_code, 200)

        r = self.client.get("/api/admin/export-csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"GP-W1-199", r.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
