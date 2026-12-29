import csv, html, json, os, sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests

API_KEY = os.environ.get("GROQ_API_KEY")
MODEL = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")
if not API_KEY:
    sys.exit("Error: GROQ_API_KEY set kora nei.")

with open("store_policy.txt", "r", encoding="utf-8") as f:
    POLICY = f.read().strip()

PRODUCTS = ""
if os.path.exists("products.txt"):
    with open("products.txt", "r", encoding="utf-8") as f:
        PRODUCTS = f.read().strip()

CSV_FILE = "tickets.csv"
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["Timestamp", "Customer Message", "Route", "Urgency", "AI Reply", "Reason", "Status"])

def ask_ai(message):
    prompt = (
        "তুমি একজন অনলাইন শপের কাস্টমার সাপোর্ট এজেন্ট। Policy ও Products দেখে মেসেজ শ্রেণিবদ্ধ করো এবং শুধু JSON দাও:\n"
        '{"route":"ROUTE_A|ROUTE_B|ROUTE_C","urgency":"low|medium|high","reply":"শুদ্ধ বাংলায় উত্তর","reason":"কারণ"}\n'
        "নিয়ম:\n"
        "- সালাম/পরিচয়/ক্যাটালগ জানতে চাওয়া বা Policy/Products-এ উত্তর থাকলে: ROUTE_A\n"
        "- অর্ডার ক্যান্সেল, ট্র্যাকিং, স্টক কনফার্মেশন বা অস্পষ্ট প্রশ্ন: ROUTE_B\n"
        "- ড্যামেজ প্রোডাক্ট, রিফান্ড, জরুরি অভিযোগ: ROUTE_C"
    )
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"Policy:\n{POLICY}\n\nProducts:\n{PRODUCTS}\n\nMessage: {message}"}
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        },
        timeout=30
    )
    data = r.json()
    if "choices" not in data:
        raise RuntimeError(str(data))
    return json.loads(data["choices"][0]["message"]["content"])

def render_admin():
    rows = []
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))
    counts = {"AUTO_RESOLVED": 0, "PENDING_HUMAN": 0, "URGENT_ALERT": 0}
    for r in reversed(reader[-30:]):
        st = r.get("Status", "")
        if st in counts:
            counts[st] += 1
        rows.append(
            f"<tr><td>{html.escape(r.get('Timestamp',''))}</td>"
            f"<td>{html.escape(r.get('Customer Message',''))}</td>"
            f"<td>{html.escape(r.get('Route',''))}</td>"
            f"<td>{html.escape(r.get('Status',''))}</td>"
            f"<td>{html.escape(r.get('AI Reply',''))}</td></tr>"
        )
    return f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8"><title>Admin Tickets</title>
    <style>body{{font-family:sans-serif;padding:24px;background:#f9fafb}}table{{width:100%;border-collapse:collapse;background:#fff}}
    th,td{{border:1px solid #e5e7eb;padding:8px;font-size:13px;text-align:left}}th{{background:#111827;color:#fff}}</style></head>
    <body><h2>Tickets Dashboard</h2>
    <p>Total: {len(reader)} | AUTO_RESOLVED: {counts['AUTO_RESOLVED']} | PENDING_HUMAN: {counts['PENDING_HUMAN']} | URGENT_ALERT: {counts['URGENT_ALERT']} | <a href="/">Chat Demo</a></p>
    <table><tr><th>Time</th><th>Message</th><th>Route</th><th>Status</th><th>Reply</th></tr>{''.join(rows)}</table></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/admin":
            body = render_admin().encode("utf-8")
        else:
            with open("demo.html", "rb") as f:
                body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/chat":
            return
        length = int(self.headers.get("Content-Length", 0))
        msg = json.loads(self.rfile.read(length).decode("utf-8")).get("message", "").strip()
        try:
            res = ask_ai(msg)
            route = res.get("route", "ROUTE_B")
            status = "AUTO_RESOLVED" if route == "ROUTE_A" else ("URGENT_ALERT" if route == "ROUTE_C" else "PENDING_HUMAN")
            res["status"] = status
            with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg, route, res.get("urgency","medium"), res.get("reply",""), res.get("reason",""), status])
            out = json.dumps(res, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
        except Exception as e:
            out = json.dumps({"error": str(e)}).encode("utf-8")
            self.send_response(500)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(out)

print("Live Demo: http://127.0.0.1:8000 | Admin: http://127.0.0.1:8000/admin")
HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
