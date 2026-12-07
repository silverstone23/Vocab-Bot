import os, json, random, urllib.request
from datetime import datetime, timezone, timedelta

MODEL = "gemini-3.5-flash-lite"
START_HOUR, END_HOUR = 0, 24  # Pakistan time, no messages outside this

now = datetime.now(timezone(timedelta(hours=5)))
if not (START_HOUR <= now.hour < END_HOUR):
    print("Quiet hours, skipping")
    raise SystemExit(0)

words = [w.strip() for w in open("words.txt") if w.strip()]
picked = random.sample(words, random.choice([2, 3]))

prompt = (
    "Write ONE natural, vivid English sentence (max 30 words) that uses all of "
    f"these words correctly: {', '.join(picked)}. "
    "Reply with only the sentence."
)

def post(url, data, headers):
    req = urllib.request.Request(url, json.dumps(data).encode(), headers)
    return urllib.request.urlopen(req)

res = post(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
    {"contents": [{"parts": [{"text": prompt}]}]},
    {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
)
sentence = json.load(res)["candidates"][0]["content"]["parts"][0]["text"].strip()

post(
    os.environ["DISCORD_WEBHOOK"],
    {"content": f"📖 {sentence}\n\n*Words: {', '.join(picked)}*"},
    {"Content-Type": "application/json", "User-Agent": "vocab-bot"},
)
