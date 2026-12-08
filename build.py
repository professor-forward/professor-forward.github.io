import html, pathlib, re, sys
from collections import Counter

writing = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "../writing")
page = pathlib.Path(__file__).with_name("index.html")


def parse(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next(l[2:].strip() for l in lines if l.startswith("# "))
    venue_line = next(l[3:].strip() for l in lines if l.startswith("## "))
    venue, _, year = venue_line.rpartition(" - ")
    text = path.read_text(encoding="utf-8")
    urls = text.split("## Urls", 1)[1] if "## Urls" in text else ""
    links = dict(re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", urls))
    url = links.get("Source") or next((u for n, u in links.items() if "scholar" not in u), "") or next(iter(links.values()), "")
    return {"title": title.rstrip("."), "venue": venue.strip(), "year": year.strip(), "url": url, "links": list(links.values())}


def item(p):
    t = html.escape(p["title"])
    if p["url"]:
        t = f'<a href="{html.escape(p["url"])}">{t}</a>'
    return (f'    <li><span class="yr">{html.escape(p["year"])}</span><span>'
            f'<span class="t">{t}</span><span class="v">{html.escape(p["venue"])}</span></span></li>')


pubs = sorted((parse(f) for f in writing.glob("publications/*.md")), key=lambda p: (p["year"], p["title"]), reverse=True)
theses = [p for p in pubs if "thesis" in p["venue"].lower()]
papers = [p for p in pubs if p not in theses]

block = "\n".join([
    "<!-- publications:start -->",
    "  <h3>Papers and articles</h3>",
    '  <ul class="pubs">', *map(item, papers), "  </ul>",
    "  <h3>Theses</h3>",
    '  <ul class="pubs">', *map(item, theses), "  </ul>",
    "  <!-- publications:end -->",
])

talks = sorted((parse(f) for f in writing.glob("talks/*.md")), key=lambda p: (p["year"], p["title"]), reverse=True)
shared = Counter(u for t in talks for u in set(t["links"]))
for t in talks:
    t["url"] = next((u for u in t["links"] if shared[u] == 1), "")
talk_block = "\n".join(["<!-- talks:start -->", '  <ul class="pubs">', *map(item, talks), "  </ul>", "  <!-- talks:end -->"])

src = page.read_text(encoding="utf-8")
out = re.sub(r"<!-- publications:start -->.*?<!-- publications:end -->", lambda _: block, src, flags=re.S)
out = re.sub(r"<!-- talks:start -->.*?<!-- talks:end -->", lambda _: talk_block, out, flags=re.S)
page.write_text(out, encoding="utf-8")
print(f"{len(papers)} papers, {len(theses)} theses, {len(talks)} talks")
