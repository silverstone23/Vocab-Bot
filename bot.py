import os, json, random, urllib.request, urllib.error

# Tries these in order. If one fails, the next is used.
MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

words = [w.strip() for w in open("words.txt") if w.strip()]
n_words = random.randint(1, 3)
n_lines = random.randint(1, 4)
picked = random.sample(words, min(n_words, len(words)))

if n_lines == 1:
    shape = "Write exactly 1 vivid sentence (max 30 words)."
else:
    shape = (
        f"Write exactly {n_lines} lines, one sentence per line, forming a tiny "
        "connected scene. Each sentence max 25 words."
    )

prompt = (
    f"{shape} Use all of these words correctly, in a way that makes their "
    f"meaning clear from context: {', '.join(picked)}. "
    "Reply with only the text. No title, no numbering, no explanation."
)

def call(url, data, headers):
    req = urllib.request.Request(url, json.dumps(data).encode(), headers)
    return urllib.request.urlopen(req, timeout=60)

text = None
for model in MODELS:
    try:
        res = call(
            "https://api.groq.com/openai/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "reasoning_effort": "low",
                "max_completion_tokens": 1500,
            },
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
                "User-Agent": "vocab-bot",
            },
        )
        text = (json.load(res)["choices"][0]["message"]["content"] or "").strip()
        if text:
            break
    except urllib.error.HTTPError as e:
        print(f"ERROR in Groq ({model}): HTTP {e.code}")
        print(e.read().decode())

if not text:
    raise SystemExit(1)

try:
    call(
        os.environ["DISCORD_WEBHOOK"],
        {"content": f"📖 {text}\n\n*Words: {', '.join(picked)}*"},
        {"Content-Type": "application/json", "User-Agent": "vocab-bot"},
    )
except urllib.error.HTTPError as e:
    print(f"ERROR in Discord: HTTP {e.code}")
    print(e.read().decode())
    raise SystemExit(1)

print("Sent:", text)
