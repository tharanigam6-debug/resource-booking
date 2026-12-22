# Quadrant Campus Resource Booking

Flask application for browsing campus facilities, creating authenticated booking
requests, preventing overlapping reservations, and approving or rejecting
requests through a protected staff workspace.

## Local development

1. Install Python 3.12 or newer.
2. Copy `.env.example` to `.env`. Set a unique `SECRET_KEY`. To create an admin
   account, set both `ADMIN_EMAIL` and `ADMIN_PASSWORD` (at least 12 characters).
3. Install and start the application:

   ```powershell
   python -m pip install -r requirements.txt
   python app.py
   ```

Without `DATABASE_URL`, local development uses SQLite at `instance/booking.db`.
Facilities are created automatically when the app starts.

## Deploy on Render

Create a **Web Service** connected to this repository:

- **Runtime:** Python
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`

Add these environment variables in Render:

- `DATABASE_URL`: the **internal connection URL** for a Render PostgreSQL database.
- `SECRET_KEY`: a long, unique random value.
- `ADMIN_EMAIL`: email for the initial staff account.
- `ADMIN_PASSWORD`: initial staff password (at least 12 characters).
- `FLASK_DEBUG`: `False`

The app creates the initial tables and facility records on startup. The configured
admin account is created automatically if it does not exist. Keep the database
and web service in the same Render region and do not commit `.env` or database
credentials.

## Booking workflow

- Users register and sign in before submitting requests.
- Pending and approved requests block overlapping time slots at the same facility.
- Admin users can approve or reject pending requests. Approval rechecks conflicts.
- Users can view the status of their own requests at **My bookings**.
