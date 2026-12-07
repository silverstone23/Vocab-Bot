import os, json, random, urllib.request, urllib.error

MODEL = "gemini-3.5-flash-lite"

words = [w.strip() for w in open("words.txt") if w.strip()]
picked = random.sample(words, random.choice([2, 3]))

prompt = (
    "Write ONE natural, vivid English sentence (max 30 words) that uses all of "
    f"these words correctly: {', '.join(picked)}. "
    "Reply with only the sentence."
)

def post(url, data, headers, name):
    req = urllib.request.Request(url, json.dumps(data).encode(), headers)
    try:
        return urllib.request.urlopen(req)
    except urllib.error.HTTPError as e:
        print(f"ERROR in {name}: HTTP {e.code}")
        print(e.read().decode()[:500])
        raise SystemExit(1)

res = post(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
    {"contents": [{"parts": [{"text": prompt}]}]},
    {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
    "Gemini",
)
sentence = json.load(res)["candidates"][0]["content"]["parts"][0]["text"].strip()

post(
    os.environ["DISCORD_WEBHOOK"],
    {"content": f"📖 {sentence}\n\n*Words: {', '.join(picked)}*"},
    {"Content-Type": "application/json", "User-Agent": "vocab-bot"},
    "Discord",
)
print("Sent:", sentence)
