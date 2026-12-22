import os
from flask import Flask, jsonify, render_template

try:
    from backend.config import BASE_DIR, Config
except ImportError:
    from config import BASE_DIR, Config


def create_app():
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder=BASE_DIR,
        static_folder=BASE_DIR,
        static_url_path="/static",
    )
    app.config.from_object(Config)

    # ------------------------------------------------------------------
    # Phase 1 Routes
    # ------------------------------------------------------------------

    @app.route("/")
    def home():
        """Render the starter home page to verify Phase 1 setup."""
        return render_template("index.html")

    @app.route("/api/health")
    def health_check():
        """Simple JSON endpoint to verify the Flask backend is running."""
        return jsonify(
            {
                "status": "ok",
                "project": "Smart Campus Resource Booking and Facility Management Platform",
                "phase": 1,
                "database": "not_connected_yet (Phase 2)",
                "message": "Flask backend is running successfully!",
            }
        )

    # ------------------------------------------------------------------
    # Basic Error Handlers
    # ------------------------------------------------------------------

    @app.errorhandler(404)
    def not_found(_error):
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": "The requested page or endpoint does not exist.",
                }
            ),
            404,
        )

    @app.errorhandler(500)
    def server_error(_error):
        return (
            jsonify(
                {
                    "error": "Internal Server Error",
                    "message": "Something went wrong on the server.",
                }
            ),
            500,
        )

    return app


app = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print("Smart Campus Resource Booking Platform - Phase 1")
    print(f"Running at: http://{Config.HOST}:{Config.PORT}")
    print("=" * 60)
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)