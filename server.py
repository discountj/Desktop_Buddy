#!/usr/bin/env python3
import json, pathlib, threading, time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.request import urlopen, Request
from urllib.error   import URLError

FOCUS_USER_ID = "d9d33c48-9b47-4cf2-8f10-49cc269b1ca7"
FOCUS_API_URL = "https://app-sigma-taupe.vercel.app/api/buddy"
_focus_cache = {"data": None, "ts": 0}

def _fetch_focus():
    try:
        url = FOCUS_API_URL + "?userId=" + FOCUS_USER_ID
        req = Request(url, headers={"Accept": "application/json"})
        with urlopen(req, timeout=8) as r:
            data = json.loads(r.read())
            _focus_cache["data"] = data
            _focus_cache["ts"] = time.time()
            print("  [Focus] fetched ok —", data.get("energyState","?"))
    except Exception as e:
      print("  [Focus] fetch error:", e)

def _focus_data():
    if time.time() - _focus_cache["ts"] > 180:
        _fetch_focus()
    return _focus_cache.get("data") or {}

def _start_focus_polling():
    def loop():
        while True:
            _fetch_focus()
            time.sleep(300)
    threading.Thread(target=loop, daemon=True).start()
    print("  [Focus] polling started")

CLAUDE_API_KEY = "YOUR_API_KEY_HERE"
PORT  = 5000
MODEL = "claude-haiku-4-5-20251001"
HERE  = pathlib.Path(__file__).parent

class Handler(BaseHTTPRequestHandler):
    def _gcal(self):
        import datetime
        data = _focus_data()
        profile = data.get("profile") or {}
        peak = profile.get("peakHours", "not set")
        today = datetime.date.today().strftime("%A, %B %d")
        energy = data.get("energyState", "neutral")
        nudge = data.get("buddyPersonality", {}).get("nudgeMessage", "")
        self._json(200, {"today": today, "energyState": energy, "isPeakHours": data.get("isPeakHours", False), "peakHours": peak, "sessionLength": profile.get("sessionLength", "25 min"), "nudge": nudge, "calendarContext": "Today is " + today + ". Energy: " + energy + ". Peak hours: " + peak + ". " + nudge})
    def log_message(self,fmt,*a): print(f"  {a[1]}  {a[0].split()[1] if a[0].split() else '?'}")
    def _focus(self):
        raw = _focus_data()
        prof = raw.get("profile") or {}
        energy = raw.get("energyState","neutral")
        is_peak = raw.get("isPeakHours", False)
        nudge = raw.get("buddyPersonality",{}).get("nudgeMessage","")
        peak_hours = prof.get("peakHours","not set")
        session_len = prof.get("sessionLength","25 min")
        personality = prof.get("personalityType","")
        emotion_map = {"energized":"excited","chill":"idle","neutral":"idle"}
        mood = raw.get("buddyMood","neutral")
        lines = [raw.get("greeting","hey.") + "."]
        if personality: lines.append(f"you are {personality}.")
        if energy=="peak": lines.append(f"peak hours right now — {peak_hours}. get the hard stuff done.")
        elif energy=="relaxed": lines.append("lower energy window. lighter tasks or a break.")
        else: lines.append(f"your peak hours are {peak_hours}.")
        if nudge: lines.append(nudge)
        lines.append("open the focus app to see your full schedule.")
        self._json(200,{
            "ok": True,
            "energyState": energy,
            "isPeakHours": is_peak,
            "buddyMood": mood,
            "buddyEmotion": emotion_map.get(mood,"idle"),
            "nudge": nudge,
            "greeting": raw.get("greeting","hey"),
            "briefing": " ".join(lines),
            "peakHours": peak_hours,
            "sessionLength": session_len,
            "personalityType": personality,
            "appUrl": "https://app-sigma-taupe.vercel.app/dashboard",
        })
    def _focus_refresh(self): _fetch_focus()
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
    def _json(self,code,obj):
        d=json.dumps(obj).encode()
        self.send_response(code);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",len(d));self._cors();self.end_headers();self.wfile.write(d)
    def _file(self,path,mime):
        d=path.read_bytes()
        self.send_response(200);self.send_header("Content-Type",mime)
        self.send_header("Content-Length",len(d));self.end_headers();self.wfile.write(d)
    def do_OPTIONS(self):
        self.send_response(204);self._cors();self.end_headers()
    def do_GET(self):
        if self.path in ("/","/index.html"):
            f=HERE/"index.html"
            if f.exists(): self._file(f,"text/html;charset=utf-8")
            else: self._json(404,{"error":"index.html missing"})
        elif self.path=="/health": self._json(200,{"status":"ok"})
        elif self.path=="/focus": self._focus()
        elif self.path=="/focus/refresh": self._focus_refresh(); self._json(200,{"ok":True})
        elif self.path=="/gcal": self._gcal()
        else: self._json(404,{"error":"not found"})
    def do_POST(self):
        if self.path!="/chat": self._json(404,{"error":"not found"}); return
        length=int(self.headers.get("Content-Length",0))
        body=json.loads(self.rfile.read(length))
        msgs=body.get("messages",[])
        system=body.get("system","You are Buddy, a friendly robot assistant.")
        if not msgs: self._json(400,{"error":"no messages"}); return
        clean=[{"role":m["role"],"content":m["content"]} for m in msgs if m.get("role") in ("user","assistant")]
        payload=json.dumps({"model":MODEL,"max_tokens":120,"system":system,"messages":clean}).encode()
        req=Request("https://api.anthropic.com/v1/messages",data=payload,
            headers={"Content-Type":"application/json","x-api-key":CLAUDE_API_KEY,"anthropic-version":"2023-06-01"},method="POST")
        try:
            with urlopen(req,timeout=20) as r:
                d=json.loads(r.read())
                self._json(200,{"reply":d["content"][0]["text"].strip()})
        except URLError as e:
            code=getattr(e,"code",500)
            self._json(code,{"error":str(getattr(e,"reason",e))})
        except Exception as e: self._json(500,{"error":str(e)})

if __name__=="__main__":
    _start_focus_polling()
    if CLAUDE_API_KEY=="YOUR_API_KEY_HERE":
        print("  Add your API key to server.py"); raise SystemExit(1)
    if not (HERE/"index.html").exists():
        print(f"  index.html not found in {HERE}"); raise SystemExit(1)
    print(f"\n  Buddy running → http://127.0.0.1:{PORT}\n  Ctrl+C to stop\n")
    try: HTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
    except KeyboardInterrupt: print("\n  Stopped.")
