import os, json, random, urllib.request, urllib.error

MODELS = ["openai/gpt-oss-20b", "openai/gpt-oss-120b"]

# Each line of words.txt: word | meaning
entries = []
for line in open("words.txt", encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    word, _, meaning = line.partition("|")
    entries.append((word.strip(), meaning.strip()))

n_words = random.randint(2, 5)
n_lines = random.randint(1, 4)
picked = random.sample(entries, min(n_words, len(entries)))

if n_lines == 1:
    shape = "Write exactly 1 vivid sentence (max 30 words)."
else:
    shape = (
        f"Write exactly {n_lines} lines, one sentence per line, forming a tiny "
        "connected scene. Each sentence max 25 words."
    )

# The AI only gets the words, NOT the meanings, so it can use them freely.
word_list = ", ".join(w for w, m in picked)
styles = [
    "a story scene",
    "dialogue between two people",
    "a character's inner thoughts",
    "a vivid description",
    "a funny everyday situation",
    "a tense or dramatic moment",
]
prompt = (
    f"{shape} Use all of these words correctly: {word_list}. "
    "You may change the word form (for example enraptured, vexing, lionized) "
    "and use each word in whatever natural way fits. "
    f"Style: {random.choice(styles)}. Use a different setting and different "
    "characters each time. "
    "Reply with only the text. No title, no numbering, no explanation."
)

words_block = "\n".join(
    f"• **{w}**: {m}" if m else f"• **{w}**" for w, m in picked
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
        {"content": f"📖 {text}\n\n**Words used**\n{words_block}"},
        {"Content-Type": "application/json", "User-Agent": "vocab-bot"},
    )
except urllib.error.HTTPError as e:
    print(f"ERROR in Discord: HTTP {e.code}")
    print(e.read().decode())
    raise SystemExit(1)

print("Sent:", text)
