import html, pathlib, re, sys
from collections import Counter

writing = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "../writing")
page = pathlib.Path(__file__).with_name("index.html")

GROUPS = [
    ("Journal articles", ["Journal article"]),
    ("Conference papers", ["Conference paper", "Conference abstract"]),
    ("Workshop papers", ["Workshop paper"]),
    ("Theses", ["PhD thesis", "Master's thesis"]),
    ("Technical reports", ["Technical report"]),
]
LINK_NAMES = {"doi": "doi", "source": "pdf", "google scholar": "scholar", "science direct": "sciencedirect"}


def sections(text):
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip().lower(): parts[i + 1].strip() for i in range(3, len(parts) - 1, 2)}


def parse(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = next(l[2:].strip() for l in lines if l.startswith("# "))
    venue, _, year = next(l[3:].strip() for l in lines if l.startswith("## ")).rpartition(" - ")
    s = sections(text)
    links = re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", s.get("urls", ""))
    return {"title": title.rstrip("."), "venue": venue.strip(), "year": year.strip(), "type": s.get("type", ""),
            "authors": " ".join(s.get("authors", "").split()), "notes": " ".join(s.get("notes", "").split()),
            "links": links}


def pub_item(p):
    order = sorted(p["links"], key=lambda l: ["doi", "source"].index(l[0].lower()) if l[0].lower() in ("doi", "source") else 9)
    links = " · ".join(f'<a href="{html.escape(u)}">{LINK_NAMES.get(n.lower(), n.lower())}</a>' for n, u in order)
    authors = f'<span class="a">{html.escape(p["authors"])}</span>' if p["authors"] else ""
    note = f'<span class="n">{html.escape(p["notes"])}</span>' if p["notes"] else ""
    return (f'    <li><span class="yr">{html.escape(p["year"])}</span><span>'
            f'<span class="t">{html.escape(p["title"])}</span>{authors}'
            f'<span class="v">{html.escape(p["venue"])}{" · " + links if links else ""}</span>{note}</span></li>')


def talk_item(t, shared):
    url = next((u for _, u in t["links"] if shared[u] == 1), "")
    title = html.escape(t["title"])
    if url:
        title = f'<a href="{html.escape(url)}">{title}</a>'
    return (f'    <li><span class="yr">{html.escape(t["year"])}</span><span>'
            f'<span class="t">{title}</span><span class="v">{html.escape(t["venue"])}</span></span></li>')


def newest(items):
    return sorted(items, key=lambda p: (p["year"], p["title"]), reverse=True)


pubs = newest(parse(f) for f in writing.glob("publications/*.md"))
out = ["<!-- publications:start -->"]
for heading, types in GROUPS:
    group = [p for p in pubs if p["type"] in types]
    if group:
        out += [f"  <h3>{heading}</h3>", '  <ul class="pubs">', *map(pub_item, group), "  </ul>"]
other = [p for p in pubs if p["type"] not in sum((t for _, t in GROUPS), [])]
if other:
    out += ["  <h3>Other</h3>", '  <ul class="pubs">', *map(pub_item, other), "  </ul>"]
out.append("  <!-- publications:end -->")

talks = newest(parse(f) for f in writing.glob("talks/*.md"))
shared = Counter(u for t in talks for u in {u for _, u in t["links"]})
talk_block = "\n".join(["<!-- talks:start -->", '  <ul class="pubs">', *(talk_item(t, shared) for t in talks), "  </ul>", "  <!-- talks:end -->"])

src = page.read_text(encoding="utf-8")
src = re.sub(r"<!-- publications:start -->.*?<!-- publications:end -->", lambda _: "\n".join(out), src, flags=re.S)
src = re.sub(r"<!-- talks:start -->.*?<!-- talks:end -->", lambda _: talk_block, src, flags=re.S)
page.write_text(src, encoding="utf-8")
print(f"{len(pubs)} publications ({len(other)} ungrouped), {len(talks)} talks")
