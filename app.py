"""NourishIQ local web server (Python standard library only)."""
from __future__ import annotations

import json
import mimetypes
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from typing import Any, Dict

from recommender import FOODS, public_food, recommend

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = BASE_DIR / "templates" / "index.html"
STATIC_DIR = (BASE_DIR / "static").resolve()
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "nourishiq.sqlite3"
MAX_BODY_BYTES = 1 * 1024 * 1024

VALID = {
    "sex": {"female", "male", "unspecified"},
    "activity": {"sedentary", "light", "moderate", "very_active"},
    "goal": {"weight_balance", "muscle_gain", "maintain_energy", "heart_health"},
    "diet": {"omnivore", "vegetarian", "vegan"},
    "health_focus": {"none", "blood_sugar", "blood_pressure", "cholesterol"},
    "allergies": {"dairy", "gluten", "soy", "peanuts", "nuts", "sesame", "eggs", "fish"},
}


@contextmanager
def db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    with db_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS recommendation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                profile_json TEXT NOT NULL,
                result_json TEXT NOT NULL
            )
        """)


def validate_profile(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Please submit a valid profile form.")
    profile: Dict[str, Any] = {}
    for field, low, high, cast in [
        ("age", 18, 85, int), ("height_cm", 130, 220, float), ("weight_kg", 35, 250, float)
    ]:
        try:
            value = cast(data.get(field))
        except (TypeError, ValueError):
            raise ValueError(f"Enter a valid {field.replace('_', ' ')}.")
        if value < low or value > high:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} must be between {low} and {high}.")
        profile[field] = value
    for field in ("sex", "activity", "goal", "diet", "health_focus"):
        value = data.get(field)
        if value not in VALID[field]:
            raise ValueError(f"Choose a valid {field.replace('_', ' ')}.")
        profile[field] = value
    allergies = data.get("allergies", [])
    if not isinstance(allergies, list) or any(item not in VALID["allergies"] for item in allergies):
        raise ValueError("One or more allergy selections are not recognised.")
    profile["allergies"] = sorted(set(allergies))
    try:
        servings = int(data.get("servings", 1))
    except (ValueError, TypeError):
        raise ValueError("Choose a valid number of servings.")
    if servings < 1 or servings > 6:
        raise ValueError("Servings must be between 1 and 6.")
    profile["servings"] = servings
    return profile


def create_recommendation(data: Dict[str, Any]) -> Dict[str, Any]:
    profile = validate_profile(data)
    result = recommend(profile)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO recommendation_history (created_at, profile_json, result_json) VALUES (?, ?, ?)",
            (created_at, json.dumps(profile), json.dumps(result)),
        )
        record_id = cursor.lastrowid
        connection.execute(
            "DELETE FROM recommendation_history WHERE id NOT IN "
            "(SELECT id FROM recommendation_history ORDER BY id DESC LIMIT 30)"
        )
    result["history_id"] = record_id
    result["created_at"] = created_at
    return result


def get_history() -> list[Dict[str, Any]]:
    with db_connection() as connection:
        rows = connection.execute(
            "SELECT id, created_at, result_json FROM recommendation_history ORDER BY id DESC LIMIT 8"
        ).fetchall()
    records = []
    for row in rows:
        result = json.loads(row["result_json"])
        records.append({
            "id": row["id"], "created_at": row["created_at"],
            "goal": result.get("profile_summary", {}).get("goal", ""),
            "top_style_label": result.get("inference", {}).get("top_style_label", "Meal plan"),
            "target_kcal": result.get("energy", {}).get("target_kcal", 0),
            "meals": [meal.get("name") for meal in result.get("meals", [])],
        })
    return records


class NourishIQHandler(BaseHTTPRequestHandler):
    server_version = "NourishIQ/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep the terminal readable while the local demo is running.
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: Dict[str, Any]) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _read_json(self) -> Dict[str, Any]:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid request length.")
        if content_length < 0 or content_length > MAX_BODY_BYTES:
            raise ValueError("The submitted data is too large.")
        raw = self.rfile.read(content_length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("Please submit valid JSON data.")
        if not isinstance(payload, dict):
            raise ValueError("Please submit a valid profile form.")
        return payload

    def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        parsed = urlsplit(self.path)
        if parsed.path == "/":
            try:
                html = TEMPLATE_PATH.read_text(encoding="utf-8")
                html = html.replace("{{ url_for('static', filename='css/style.css') }}", "/static/css/style.css")
                html = html.replace("{{ url_for('static', filename='js/app.js') }}", "/static/js/app.js")
                html = html.replace("{{ url_for('static', filename='img/hero-bowl.svg') }}", "/static/img/hero-bowl.svg")
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            except OSError:
                self._json(500, {"error": "The website template could not be loaded."})
            return

        if parsed.path.startswith("/static/"):
            self._serve_static(parsed.path)
            return

        if parsed.path == "/api/health":
            self._json(200, {"status": "ok", "app": "NourishIQ", "engine": "Bayesian Belief Network + recipe knowledge base"})
            return

        if parsed.path == "/api/foods":
            query = parse_qs(parsed.query)
            category = query.get("category", ["all"])[0]
            search = query.get("q", [""])[0].strip().lower()
            results = [food for food in FOODS if category == "all" or food["category"] == category]
            if search:
                results = [food for food in results if search in food["name"].lower() or search in food["description"].lower()]
            self._json(200, {"foods": [public_food(food) for food in results], "count": len(results)})
            return

        if parsed.path == "/api/history":
            self._json(200, {"history": get_history()})
            return

        self._json(404, {"error": "The requested page or API endpoint was not found."})

    def _serve_static(self, request_path: str) -> None:
        relative = unquote(request_path[len("/static/"):])
        candidate = (STATIC_DIR / relative).resolve()
        if not candidate.is_relative_to(STATIC_DIR) or not candidate.is_file():
            self._json(404, {"error": "Static file not found."})
            return
        content_type, _encoding = mimetypes.guess_type(str(candidate))
        if candidate.suffix.lower() == ".svg":
            content_type = "image/svg+xml"
        try:
            self._send(200, candidate.read_bytes(), f"{content_type or 'application/octet-stream'}")
        except OSError:
            self._json(404, {"error": "Static file not found."})

    def do_POST(self) -> None:  # noqa: N802
        if urlsplit(self.path).path != "/api/recommend":
            self._json(404, {"error": "The requested API endpoint was not found."})
            return
        try:
            result = create_recommendation(self._read_json())
            self._json(200, result)
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
        except Exception:
            self.log_error("Recommendation generation failed")
            self._json(500, {"error": "Something went wrong while building your plan. Please review the form and try again."})

    def do_DELETE(self) -> None:  # noqa: N802
        if urlsplit(self.path).path != "/api/history":
            self._json(404, {"error": "The requested API endpoint was not found."})
            return
        try:
            with db_connection() as connection:
                connection.execute("DELETE FROM recommendation_history")
            self._json(200, {"status": "cleared"})
        except Exception:
            self._json(500, {"error": "Could not clear recommendation history."})


def main() -> None:
    init_db()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    server = ThreadingHTTPServer((host, port), NourishIQHandler)
    print("\n  NourishIQ is running")
    print(f"  Open http://{host}:{port} in your browser")
    print("  Press Ctrl+C to stop the server\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping NourishIQ...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
