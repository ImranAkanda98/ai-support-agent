import csv
import json
import os
import sys
from datetime import datetime
import requests

API_KEY = os.environ.get("GROQ_API_KEY")
MODEL = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")

if not API_KEY:
    sys.exit("Error: GROQ_API_KEY set kora nei. Run: export GROQ_API_KEY='your_key'")

with open("store_policy.txt", "r", encoding="utf-8") as f:
    policy = f.read().strip()

CSV_FILE = "tickets.csv"

def init_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Customer Message", "Route", "Urgency", "AI Reply", "Reason", "Status"])

def ask_ai(message):
    system_prompt = (
        "তুমি একটি অনলাইন শপের কাস্টমার সাপোর্ট ট্রায়াজ এজেন্ট। নিচের Policy দেখে মেসেজটিকে শ্রেণিবদ্ধ করো এবং "
        "শুধুমাত্র বৈধ JSON আউটপুট দাও। কোনো অতিরিক্ত লেখা বা markdown দিও না।\n"
        "শুদ্ধ, স্পষ্ট ও স্বাভাবিক বাংলা বানানে উত্তর দাও।\n\n"
        "রাউট নিয়ম:\n"
        "- ROUTE_A: Policy-তে স্পষ্ট উত্তর থাকলে (অটো রিপ্লাই)।\n"
        "- ROUTE_B: অর্ডার ক্যান্সেল, ট্র্যাকিং বা অস্পষ্ট/বাইরের প্রশ্ন হলে (হিউম্যান রিভিউ)।\n"
        "- ROUTE_C: ড্যামেজ প্রোডাক্ট, রিফান্ড দাবি বা জরুরি অভিযোগ হলে (জরুরি অ্যালার্ট)।\n\n"
        'JSON ফরম্যাট: {"route": "ROUTE_A|ROUTE_B|ROUTE_C", "urgency": "low|medium|high", "reply": "বাংলায় শুদ্ধ ও সংক্ষিপ্ত উত্তর", "reason": "কেন এই রাউট"}'
    )
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Policy:\n{policy}\n\nকাস্টমার মেসেজ: {message}"}
        ],
        "temperature": 0.1,
        "response_format": {"type": "json_object"}
    }
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=30
    )
    data = r.json()
    if "choices" not in data:
        raise RuntimeError(f"API Error: {data}")
    return json.loads(data["choices"][0]["message"]["content"])

def log_ticket(message, result):
    route = result.get("route", "ROUTE_B")
    status = "AUTO_RESOLVED" if route == "ROUTE_A" else ("URGENT_ALERT" if route == "ROUTE_C" else "PENDING_HUMAN")
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            message,
            route,
            result.get("urgency", "medium"),
            result.get("reply", ""),
            result.get("reason", ""),
            status
        ])
    return status

init_csv()
print("=== AI Customer Support Agent (Tickets Logger) ===")
print("কাস্টমারের মেসেজ লিখুন (বের হতে লিখুন: exit)\n")

while True:
    msg = input("Customer: ").strip()
    if msg.lower() in ("exit", "quit"):
        print("\nসব টিকিট tickets.csv ফাইলে সেভ হয়েছে।")
        break
    if not msg:
        continue
    try:
        res = ask_ai(msg)
        status = log_ticket(msg, res)
        print(f"  [Route: {res['route']} | Urgency: {res['urgency']} | Status: {status}]")
        print(f"  AI Reply: {res['reply']}\n")
    except Exception as e:
        print(f"  Error: {e}\n")
