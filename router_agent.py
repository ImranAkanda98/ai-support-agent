import json
import os
import sys
import requests

API_KEY = os.environ.get("GROQ_API_KEY")
MODEL = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")

if not API_KEY:
    sys.exit("Error: GROQ_API_KEY set kora nei.")

with open("store_policy.txt", "r", encoding="utf-8") as f:
    policy = f.read().strip()

message = " ".join(sys.argv[1:]) or "ঢাকার ভেতরে ডেলিভারি চার্জ কত?"

system_prompt = (
    "তুমি একটি কাস্টমার সাপোর্ট ট্রায়াজ এজেন্ট। নিচের Policy দেখে মেসেজটিকে শ্রেণিবদ্ধ করো এবং "
    "শুধুমাত্র বৈধ JSON আউটপুট দাও। কোনো অতিরিক্ত লেখা বা markdown দিও না।\n\n"
    "রাউট নিয়ম:\n"
    "- ROUTE_A: Policy-তে স্পষ্ট উত্তর থাকলে।\n"
    "- ROUTE_B: অর্ডার ক্যান্সেল, ট্র্যাকিং বা অস্পষ্ট/বাইরের প্রশ্ন হলে।\n"
    "- ROUTE_C: ড্যামেজ প্রোডাক্ট, রিফান্ড দাবি বা জরুরি অভিযোগ হলে।\n\n"
    'JSON ফরম্যাট: {"route": "ROUTE_A|ROUTE_B|ROUTE_C", "urgency": "low|medium|high", "reply": "বাংলায় সংক্ষিপ্ত উত্তর", "reason": "কেন এই রাউট"}'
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
if "choices" in data:
    result = json.loads(data["choices"][0]["message"]["content"])
    print(json.dumps(result, ensure_ascii=False, indent=2))
else:
    print("API Error:", data)
