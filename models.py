from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint
from werkzeug.security import check_password_hash

db = SQLAlchemy()


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(16), nullable=False, default="user")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    @property
    def is_admin(self):
        return self.role == "admin"

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Facility(db.Model):
    id = db.Column(db.String(32), primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(64), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    location = db.Column(db.String(120), nullable=False)
    bookings = db.relationship("Booking", back_populates="facility")


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    facility_id = db.Column(
        db.String(32), db.ForeignKey("facility.id"), nullable=False, index=True
    )
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    purpose = db.Column(db.String(1000), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(16), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    facility = db.relationship("Facility", back_populates="bookings")
    requester = db.relationship("User")

    __table_args__ = (
        CheckConstraint("start_time < end_time", name="booking_time_order"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="booking_status_valid",
        ),
    )
