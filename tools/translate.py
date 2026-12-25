"""Build the English version from a release of the original. Reads the original's files as text; never runs them.
Usage: translate.py ORIGINAL_DIR OUTPUT_DIR REPORT.md"""
import json, os, re, sys
src, out, report = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
read = lambda *p: open(os.path.join(*p), encoding="utf-8", newline="").read()
def write(text, *p):
    with open(os.path.join(*p), "w", encoding="utf-8", newline="") as f: f.write(text)
phrases = json.loads(read(here, "phrases.json"))
order = sorted(phrases, key=len, reverse=True)
CJK = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")
ESC = re.compile(r"\\u([0-9A-Fa-f]{4})")
# Chinese that is part of how the code works: page selectors, text-counting patterns, and the bundled stylesheet.
KEEP = re.compile(r"辅助入口|trimmed\.(match|replace)\(/|^\s*const css = ")
todo, problems, used = [], [], set()
lines = read(src, "main.js").split("\n")
for i, line in enumerate(lines):
    d = ESC.sub(lambda m: chr(int(m[1], 16)) if int(m[1], 16) >= 0x2000 else m[0], line)
    if not CJK.search(d) or KEEP.search(d): continue
    original = d.strip()[:200]
    for k in order:
        if k in d: d = d.replace(k, phrases[k]); used.add(k)
    if CJK.search(d): todo.append((i + 1, original))
    lines[i] = d
js = "\n".join(lines)
OLD, NEW = "com.stylekit.edgeever.liquid-glass", "com.edgeever-home.liquid-glass-english"
if js.count('"%s"' % OLD) != 1: problems.append("The plugin ID was expected once in main.js but appears %d times." % js.count('"%s"' % OLD))
js = js.replace('"%s"' % OLD, '"%s"' % NEW)
pane = '<div data-studio-pane="background" hidden></div>'
broken = re.compile(r"(</details>\s*</div>\s*)" + re.escape(pane))
if broken.search(js): js = broken.sub(lambda m: m[1] + "</div>\n      " + pane, js)
else: problems.append("The empty Background tab fix was not applied: the pop-up's layout changed, or the author fixed it. Check that tab.")
m = json.loads(read(src, "manifest.json"))
base, before = m["version"], json.loads(read(here, "..", "manifest.json"))
if m["id"] != OLD: problems.append("The original's manifest has a different ID.")
x, y, z = map(int, re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", base).groups())
version = "%d.%d.%d" % (x, y, z * 100 + 1)  # leaves room for our own fixes, and always sorts after the last one
m.update(id=NEW, version=version, name=before["name"], description=before["description"])
os.makedirs(out, exist_ok=True)
write(js, out, "main.js"); write(json.dumps(m, ensure_ascii=False, indent=2), out, "manifest.json"); write(read(src, "styles.css"), out, "styles.css")
hosts = lambda t: set(re.findall(r"(?:https?|wss?)://([A-Za-z0-9.-]+\.[A-Za-z]{2,})", t))
old_js = read(here, "..", "main.js")
risky = {w: js.count(w) - old_js.count(w) for w in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "eval(", "new Function", "importScripts", "document.cookie") if js.count(w) > old_js.count(w)}
new_perms = sorted(set(m.get("permissions", [])) - set(before.get("permissions", [])))
new_hosts = sorted(hosts(js) - hosts(old_js))
code = lambda v: "`%s`" % str(v).replace("`", "'").replace("\n", " ")
bullets = lambda xs: "\n".join("- " + x for x in xs) or "- None"
write("""Draft English version **%s**, made from the original **%s**. Nothing has been released.

**Still in Chinese (%d)**
%s

**Needs checking (%d)**
%s

**Safety review: new since the current version**
- Permissions: %s
- Websites named in the code: %s
- Network or code-running calls: %s

Before releasing: translate anything listed above, read the author's changes, and test both tabs, rain and snow in a private copy.
""" % (version, base, len(todo), bullets("line %d: %s" % (n, code(t)) for n, t in todo), len(problems), bullets(problems),
       ", ".join(map(code, new_perms)) or "none", ", ".join(map(code, new_hosts)) or "none", ", ".join("%s +%d" % (code(k), v) for k, v in risky.items()) or "none"), report)
print("version", version, "| untranslated", len(todo), "| problems", len(problems), "| unused phrases", len(phrases) - len(used))
