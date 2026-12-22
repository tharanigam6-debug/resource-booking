# Smart Campus Resource Booking

## Deploy on Render

Create a **Web Service** connected to this repository and use:

- **Runtime:** Python
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app --bind 0.0.0.0:$PORT`

Render provides the `PORT` environment variable. The app binds to that port
through Gunicorn; no `.env` file is required for deployment.

## Run locally

```powershell
python -m pip install -r requirements.txt
python app.py
```