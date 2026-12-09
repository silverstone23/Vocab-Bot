import os, json, random, re, urllib.request, urllib.error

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

# The AI only gets the words, NOT your stored meanings, so it can use them freely.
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
    "Then, for each word, explain in a short phrase (max 12 words) what it "
    "means as used in YOUR sentence(s). "
    "Reply with ONLY valid JSON in exactly this shape, nothing else: "
    '{"text": "the line(s), separated by \\n", '
    '"uses": {"word": "meaning in this sentence"}}. '
    "The keys in uses must be the base words exactly as I gave them: "
    f"{word_list}."
)

def call(url, data, headers):
    req = urllib.request.Request(url, json.dumps(data).encode(), headers)
    return urllib.request.urlopen(req, timeout=60)

def parse(raw):
    """Pull the JSON out of the reply. Returns (text, uses) or (raw, {})."""
    try:
        m = re.search(r"\{.*\}", raw, re.S)
        obj = json.loads(m.group(0))
        return str(obj["text"]).strip(), dict(obj.get("uses", {}))
    except Exception:
        return raw.strip(), {}

raw = None
for model in MODELS:
    try:
        res = call(
            "https://api.groq.com/openai/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "reasoning_effort": "low",
                "max_completion_tokens": 2500,
            },
            {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
                "User-Agent": "vocab-bot",
            },
        )
        raw = (json.load(res)["choices"][0]["message"]["content"] or "").strip()
        if raw:
            break
    except urllib.error.HTTPError as e:
        print(f"ERROR in Groq ({model}): HTTP {e.code}")
        print(e.read().decode())

if not raw:
    raise SystemExit(1)

text, uses = parse(raw)

blocks = []
for w, m in picked:
    lines = [f"• **{w}**"]
    if m:
        lines.append(f"   📘 Meaning: {m}")
    ctx = uses.get(w) or uses.get(w.lower())
    if ctx:
        lines.append(f"   🎯 In this sentence: {ctx}")
    blocks.append("\n".join(lines))
words_block = "\n".join(blocks)

content = f"📖 {text}\n\n**Words used**\n{words_block}"
if len(content) > 1990:  # Discord's message limit is 2000 characters
    content = content[:1990] + "…"

try:
    call(
        os.environ["DISCORD_WEBHOOK"],
        {"content": content},
        {"Content-Type": "application/json", "User-Agent": "vocab-bot"},
    )
except urllib.error.HTTPError as e:
    print(f"ERROR in Discord: HTTP {e.code}")
    print(e.read().decode())
    raise SystemExit(1)

print("Sent:", text)
