#!/usr/bin/env python3
"""
buddy_focus_integration.py
Drop this file into Buddy_App_v4/ alongside server.py.
It adds a /focus endpoint to the Flask app so index.html
can fetch the user's Focus schedule, profile, and nudge.

HOW TO INTEGRATE:

1. Copy this file into Buddy_App_v4/

2. In server.py, find where the Flask app is created:
      app = Flask(__name__)
   Add this line right after it:
      from buddy_focus_integration import register_focus_routes
      register_focus_routes(app, USER_ID="d9d33c48-9b47-4cf2-8f10-49cc269b1ca7")

3. That's it. The endpoint /focus is now available.

4. In index.html, call it like:
      const res = await fetch('/focus');
      const data = await res.json();
      // data.energyState, data.buddyMood, data.nudge, data.briefing, etc.
"""

import requests
import threading
import time
from datetime import datetime

FOCUS_API_URL = "https://app-sigma-taupe.vercel.app/api/buddy"

# Cache so we don't hit the API on every request
_cache = {"data": None, "fetched_at": None}
_cache_ttl = 180  # seconds before refreshing


def fetch_focus_data(user_id: str) -> dict:
    """Fetch fresh data from Focus API."""
    try:
        resp = requests.get(
            FOCUS_API_URL,
            params={"userId": user_id},
            timeout=8
        )
        resp.raise_for_status()
        data = resp.json()
        _cache["data"] = data
        _cache["fetched_at"] = datetime.now()
        print(f"[Focus] Fetched at {_cache['fetched_at'].strftime('%H:%M:%S')}")
        return data
    except Exception as e:
        print(f"[Focus] Fetch error: {e}")
        return _cache.get("data") or {}


def get_focus_data(user_id: str) -> dict:
    """Return cached data if fresh, otherwise fetch."""
    fetched_at = _cache.get("fetched_at")
    if fetched_at and (datetime.now() - fetched_at).seconds < _cache_ttl:
        return _cache["data"]
    return fetch_focus_data(user_id)


def build_response(user_id: str) -> dict:
    """Build a clean response dict for index.html to consume."""
    raw = get_focus_data(user_id) or {}
    profile = raw.get("profile") or {}

    energy = raw.get("energyState", "neutral")
    is_peak = raw.get("isPeakHours", False)
    mood = raw.get("buddyMood", "neutral")
    nudge = raw.get("buddyPersonality", {}).get("nudgeMessage", "")
    greeting = raw.get("greeting", "hey.")
    peak_hours = profile.get("peakHours", "not set")
    session_len = profile.get("sessionLength", "25 min")
    personality = profile.get("personalityType", "")
    summary = profile.get("summary", "")

    # Build morning briefing string for TTS
    lines = [f"{greeting}."]
    if personality:
        lines.append(f"you are {personality}.")
    if energy == "peak":
        lines.append(f"you are in your peak hours right now — {peak_hours}.")
        lines.append(f"your sessions run {session_len}. get the hard stuff done.")
    elif energy == "relaxed":
        lines.append("this is a lower energy window for you.")
        lines.append("good time for lighter tasks or a break.")
    else:
        lines.append(f"your peak hours are {peak_hours}.")
    if nudge:
        lines.append(nudge)
    lines.append("open the focus app to see your full schedule.")
    briefing = " ".join(lines)

    # Map to Buddy face emotion names (match whatever mood strings index.html uses)
    emotion_map = {
        "energized": "excited",
        "chill":     "idle",
        "neutral":   "idle",
    }

    return {
        "ok": True,
        "energyState": energy,
        "isPeakHours": is_peak,
        "buddyMood": mood,
        "buddyEmotion": emotion_map.get(mood, "idle"),
        "nudge": nudge,
        "greeting": greeting,
        "briefing": briefing,
        "peakHours": peak_hours,
        "sessionLength": session_len,
        "personalityType": personality,
        "summary": summary,
        "appUrl": "https://app-sigma-taupe.vercel.app/dashboard",
    }


def start_background_polling(user_id: str, interval: int = 300):
    """Refresh Focus data in the background every N seconds."""
    def loop():
        while True:
            fetch_focus_data(user_id)
            time.sleep(interval)
    t = threading.Thread(target=loop, daemon=True)
    t.start()
    print(f"[Focus] Background polling every {interval}s")


def register_focus_routes(app, user_id: str, poll_interval: int = 300):
    """
    Call this in server.py after creating the Flask app.
    Registers /focus and /focus/briefing endpoints.
    Starts background polling automatically.
    """

    @app.route("/focus")
    def focus_data():
        from flask import jsonify
        return jsonify(build_response(user_id))

    @app.route("/focus/briefing")
    def focus_briefing():
        from flask import jsonify
        data = build_response(user_id)
        return jsonify({"briefing": data["briefing"]})

    @app.route("/focus/refresh")
    def focus_refresh():
        from flask import jsonify
        fresh = fetch_focus_data(user_id)
        return jsonify({"ok": bool(fresh), "energyState": (fresh or {}).get("energyState", "neutral")})

    # Start background poll
    start_background_polling(user_id, interval=poll_interval)
    print(f"[Focus] Routes registered: /focus  /focus/briefing  /focus/refresh")


# ── Standalone test ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    USER_ID = "d9d33c48-9b47-4cf2-8f10-49cc269b1ca7"
    data = build_response(USER_ID)
    print("\n── Focus Integration Test ──────────────────")
    for k, v in data.items():
        print(f"  {k:18}: {v}")
