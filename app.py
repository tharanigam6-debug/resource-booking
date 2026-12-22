import os
from datetime import date, time
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from config import BASE_DIR, Config
from models import Booking, Facility, User, db

login_manager = LoginManager()
csrf = CSRFProtect()

FACILITIES = [
    {
        "id": "rm-101",
        "name": "Hale Hall 101",
        "type": "Classroom",
        "capacity": 40,
        "location": "Hale Hall",
    },
    {
        "id": "lab-cs2",
        "name": "CS Lab 2",
        "type": "Computer Lab",
        "capacity": 24,
        "location": "Tech Building",
    },
    {
        "id": "aud-main",
        "name": "Main Auditorium",
        "type": "Auditorium",
        "capacity": 300,
        "location": "Student Center",
    },
    {
        "id": "court-a",
        "name": "Gym Court A",
        "type": "Sports Court",
        "capacity": 20,
        "location": "Athletics Complex",
    },
    {
        "id": "conf-2b",
        "name": "Conference Room 2B",
        "type": "Meeting Room",
        "capacity": 12,
        "location": "Admin Building",
    },
    {
        "id": "studio-1",
        "name": "Media Studio 1",
        "type": "Studio",
        "capacity": 8,
        "location": "Arts Wing",
    },
]


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if os.getenv("RENDER", "").lower() == "true":
        required_settings = (
            "DATABASE_URL",
            "SECRET_KEY",
            "ADMIN_EMAIL",
            "ADMIN_PASSWORD",
        )
        missing_settings = [
            setting for setting in required_settings if not os.getenv(setting)
        ]
        if missing_settings:
            missing = ", ".join(missing_settings)
            raise RuntimeError(
                f"Set these required Render environment variables: {missing}"
            )
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "login"
    login_manager.login_message_category = "warning"
    csrf.init_app(app)

    with app.app_context():
        db.create_all()
        seed_facilities()
        seed_admin(app)

    @app.route("/")
    def home():
        facilities = Facility.query.order_by(Facility.name).all()
        return render_template("facilities.html", facilities=facilities)

    @app.get("/api/health")
    def health_check():
        return {"status": "ok"}

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("home"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not name or not email or not password:
                flash("Please complete every field.", "error")
            elif len(name) > 120 or len(email) > 254 or not is_valid_email(email):
                flash("Enter a valid name and email address.", "error")
            elif len(password) < 8:
                flash("Password must be at least 8 characters.", "error")
            elif password != confirm_password:
                flash("Passwords do not match.", "error")
            elif User.query.filter_by(email=email).first():
                flash("An account with that email already exists.", "error")
            else:
                user = User(
                    name=name,
                    email=email,
                    password_hash=generate_password_hash(password),
                )
                db.session.add(user)
                db.session.commit()
                login_user(user)
                flash("Your account is ready. You can now request a booking.", "success")
                return redirect(url_for("home"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("home"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter_by(email=email).first()
            if user and user.check_password(password):
                login_user(user)
                return redirect(url_for("home"))
            flash("Email or password is incorrect.", "error")
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        flash("You have been signed out.", "success")
        return redirect(url_for("home"))

    @app.route("/book", defaults={"facility_id": None}, methods=["GET", "POST"])
    @app.route("/book/<string:facility_id>", methods=["GET", "POST"])
    @login_required
    def book(facility_id):
        facilities = Facility.query.order_by(Facility.name).all()
        selected_facility = next(
            (item for item in facilities if item.id == facility_id), None
        )
        if facility_id and selected_facility is None:
            abort(404)

        if request.method == "POST":
            selected_facility = db.session.get(
                Facility, request.form.get("facility_id", "")
            )
            purpose = request.form.get("purpose", "").strip()
            booking_date = parse_value(date.fromisoformat, request.form.get("date"))
            start_time = parse_value(time.fromisoformat, request.form.get("start"))
            end_time = parse_value(time.fromisoformat, request.form.get("end"))

            if not selected_facility or not purpose or not booking_date or not start_time or not end_time:
                flash("Please complete every field with a valid facility and time.", "error")
            elif booking_date < date.today():
                flash("Bookings must be for today or a future date.", "error")
            elif start_time >= end_time:
                flash("End time must be after start time.", "error")
            else:
                db.session.execute(
                    select(Facility)
                    .where(Facility.id == selected_facility.id)
                    .with_for_update()
                )
                if has_conflict(
                    selected_facility.id, booking_date, start_time, end_time
                ):
                    flash(
                        "That time overlaps another pending or approved booking. "
                        "Choose a different slot.",
                        "error",
                    )
                else:
                    booking = Booking(
                        facility_id=selected_facility.id,
                        user_id=current_user.id,
                        purpose=purpose,
                        date=booking_date,
                        start_time=start_time,
                        end_time=end_time,
                    )
                    db.session.add(booking)
                    db.session.commit()
                    flash("Booking request submitted for approval.", "success")
                    return redirect(url_for("my_bookings"))
        return render_template(
            "booking_form.html",
            facilities=facilities,
            selected_facility=selected_facility,
            today=date.today().isoformat(),
        )

    @app.route("/my-bookings")
    @login_required
    def my_bookings():
        bookings = (
            Booking.query.filter_by(user_id=current_user.id)
            .order_by(Booking.created_at.desc())
            .all()
        )
        return render_template("my_bookings.html", bookings=bookings)

    @app.route("/admin")
    @login_required
    @admin_required
    def admin():
        bookings = Booking.query.order_by(
            (Booking.status == "pending").desc(), Booking.created_at.desc()
        ).all()
        return render_template("admin.html", bookings=bookings)

    @app.post("/admin/bookings/<int:booking_id>/<string:decision>")
    @login_required
    @admin_required
    def decide_booking(booking_id, decision):
        if decision not in ("approved", "rejected"):
            abort(404)
        booking = db.get_or_404(Booking, booking_id)
        if decision == "approved":
            db.session.execute(
                select(Facility)
                .where(Facility.id == booking.facility_id)
                .with_for_update()
            )
            if has_conflict(
                booking.facility_id,
                booking.date,
                booking.start_time,
                booking.end_time,
                ignore_id=booking.id,
            ):
                flash(
                    "This request now overlaps an approved booking and cannot be approved.",
                    "error",
                )
                return redirect(url_for("admin"))
        booking.status = decision
        db.session.commit()
        flash(f"Booking {decision}.", "success")
        return redirect(url_for("admin"))

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(403)
    def forbidden(_error):
        return (
            render_template(
                "error.html",
                code=403,
                message="You do not have permission to access this page.",
            ),
            403,
        )

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return (
            render_template(
                "error.html",
                code=500,
                message="The server could not complete that request.",
            ),
            500,
        )

    return app


def parse_value(parser, value):
    try:
        return parser(value or "")
    except ValueError:
        return None


def is_valid_email(value):
    local, separator, domain = value.partition("@")
    return bool(
        separator
        and local
        and domain
        and " " not in value
        and "." in domain
        and not domain.startswith(".")
        and not domain.endswith(".")
    )


def has_conflict(facility_id, booking_date, start_time, end_time, ignore_id=None):
    query = Booking.query.filter(
        Booking.facility_id == facility_id,
        Booking.date == booking_date,
        Booking.status != "rejected",
        Booking.start_time < end_time,
        Booking.end_time > start_time,
    )
    if ignore_id is not None:
        query = query.filter(Booking.id != ignore_id)
    return db.session.query(query.exists()).scalar()


def seed_facilities():
    for data in FACILITIES:
        if db.session.get(Facility, data["id"]) is None:
            db.session.add(Facility(**data))
    db.session.commit()


def seed_admin(app):
    email = app.config.get("ADMIN_EMAIL", "").strip().lower()
    password = app.config.get("ADMIN_PASSWORD", "")
    if bool(email) != bool(password):
        raise RuntimeError("Set both ADMIN_EMAIL and ADMIN_PASSWORD to configure admin.")
    if not email:
        return
    if not is_valid_email(email):
        raise RuntimeError("ADMIN_EMAIL must be a valid email address.")
    if len(password) < 12:
        raise RuntimeError("ADMIN_PASSWORD must be at least 12 characters.")

    admin_user = User.query.filter_by(email=email).first()
    if admin_user is None:
        admin_user = User(
            name=app.config.get("ADMIN_NAME", "Campus Administrator"),
            email=email,
            password_hash=generate_password_hash(password),
            role="admin",
        )
        db.session.add(admin_user)
    elif admin_user.role != "admin":
        admin_user.role = "admin"
    db.session.commit()


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


app = create_app()

if __name__ == "__main__":
    print(f"Running at: http://{Config.HOST}:{Config.PORT}")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
