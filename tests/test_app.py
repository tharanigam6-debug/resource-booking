import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from app import create_app
from models import Booking, db


class BookingAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temp_dir.name, "test.db")
        self.app = create_app(
            {
                "TESTING": True,
                "WTF_CSRF_ENABLED": False,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///" + database_path.replace("\\", "/"),
                "ADMIN_EMAIL": "admin@example.edu",
                "ADMIN_PASSWORD": "safe-test-password-123",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.temp_dir.cleanup()

    def register(self, email="student@example.edu"):
        return self.client.post(
            "/register",
            data={
                "name": "Campus Student",
                "email": email,
                "password": "student-password-123",
                "confirm_password": "student-password-123",
            },
            follow_redirects=True,
        )

    def test_health_check_and_render_configuration_validation(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

        with patch.dict(
            os.environ,
            {
                "RENDER": "true",
                "DATABASE_URL": "",
                "SECRET_KEY": "",
                "ADMIN_EMAIL": "",
                "ADMIN_PASSWORD": "",
            },
        ):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                create_app({"TESTING": True})

    def test_registration_booking_and_overlap_validation(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Campus Student", response.data)

        booking_data = {
            "facility_id": "rm-101",
            "purpose": "Study group",
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "10:00",
            "end": "11:00",
        }
        first = self.client.post("/book/rm-101", data=booking_data, follow_redirects=True)
        self.assertEqual(first.status_code, 200)
        self.assertIn(b"pending", first.data)

        overlap = self.client.post("/book/rm-101", data=booking_data, follow_redirects=True)
        self.assertEqual(overlap.status_code, 200)
        self.assertIn(b"overlaps another", overlap.data)
        with self.app.app_context():
            self.assertEqual(Booking.query.count(), 1)

    def test_admin_can_approve_and_regular_user_cannot_open_admin(self):
        self.register()
        user_response = self.client.get("/admin")
        self.assertEqual(user_response.status_code, 403)

        booking = self.client.post(
            "/book/rm-101",
            data={
                "facility_id": "rm-101",
                "purpose": "Project meeting",
                "date": (date.today() + timedelta(days=2)).isoformat(),
                "start": "13:00",
                "end": "14:00",
            },
            follow_redirects=True,
        )
        self.assertEqual(booking.status_code, 200)

        self.client.post("/logout", follow_redirects=True)
        login = self.client.post(
            "/login",
            data={"email": "admin@example.edu", "password": "safe-test-password-123"},
            follow_redirects=True,
        )
        self.assertEqual(login.status_code, 200)
        admin_page = self.client.get("/admin")
        self.assertEqual(admin_page.status_code, 200)
        self.assertIn(b"Booking approvals", admin_page.data)

        with self.app.app_context():
            booking_id = Booking.query.one().id
        response = self.client.post(
            f"/admin/bookings/{booking_id}/approved", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(db.session.get(Booking, booking_id).status, "approved")


if __name__ == "__main__":
    unittest.main()
