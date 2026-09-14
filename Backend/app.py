from flask import Flask, jsonify, render_template, send_from_directory, session, redirect, url_for
from db import get_db_connection
from routes.auth import auth
from routes.api_routes import api_routes
from routes.ai_routes import ai_routes
import os
from functools import wraps
from scheduler import start_scheduler


app = Flask(
    __name__,
    template_folder=os.path.join("..", "Frontend", "templates"),
    static_folder=os.path.join("..", "Frontend", "static"),
    static_url_path="/static"
)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

# =========================================================
# PREVENT CACHING OF PROTECTED PAGES
# =========================================================

@app.after_request
def add_no_cache_headers(response):

    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0, private"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response


# =========================================================
# LOGIN REQUIRED DECORATOR
# =========================================================

def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            return """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Redirecting...</title>
            </head>
            <body>
                <script>
                    window.location.replace("/login");
                </script>
            </body>
            </html>
            """

        return view_function(*args, **kwargs)

    return wrapped_view


# =========================================================
# REGISTER BLUEPRINTS
# =========================================================

app.register_blueprint(auth, url_prefix="/auth")
app.register_blueprint(api_routes, url_prefix="/apis")
app.register_blueprint(ai_routes, url_prefix="/ai")


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return jsonify({
        "message": "APIWatch Backend is running successfully!"
    })


# =========================================================
# PROTECTED DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template("dashboard.html")


# =========================================================
# PROTECTED API MANAGEMENT
# =========================================================

@app.route("/dashboard/apis")
@login_required
def api_management():

    return render_template("api_management.html")

@app.route("/api-details/<int:api_id>")
@login_required
def api_details(api_id):
    return render_template("api_details.html")


# =========================================================
# PROTECTED EDIT API
# =========================================================

@app.route("/edit-api/<int:api_id>")
@login_required
def edit_api_page(api_id):

    return render_template("edit_api.html")


# =========================================================
# PROTECTED ALERTS
# =========================================================

@app.route("/dashboard/alerts")
@login_required
def alerts_page():

    return render_template("alerts.html")


# =========================================================
# PROTECTED HISTORY
# =========================================================

@app.route("/dashboard/history")
@login_required
def history_page():

    return render_template("history.html")


# =========================================================
# PROTECTED ADD API
# =========================================================

@app.route("/add-api")
@login_required
def add_api_page():

    return render_template("add_api.html")


# =========================================================
# DATABASE TEST
# =========================================================

@app.route("/test-db")
def test_db():

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SHOW TABLES")

        tables = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify({
            "status": "success",
            "message": "MySQL database connected successfully!",
            "tables": [table[0] for table in tables]
        })

    except Exception as e:

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


# =========================================================
# PUBLIC PAGES
# =========================================================

@app.route("/register")
def register_page():

    return render_template("register.html")


@app.route("/login")
def login_page():

    return render_template("login.html")


# =========================================================
# FAVICON
# =========================================================

@app.route("/favicon.ico")
def favicon():

    return send_from_directory(
        app.static_folder,
        "favicon.ico",
        mimetype="image/vnd.microsoft.icon"
    )


# =========================================================
# START APPLICATION
# =========================================================

if __name__ == "__main__":
    scheduler = start_scheduler()
    app.run(
        debug=False,
        use_reloader=False
    )

