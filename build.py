import html, pathlib, re, sys

writing = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "../writing")
page = pathlib.Path(__file__).with_name("index.html")


def parse(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next(l[2:].strip() for l in lines if l.startswith("# "))
    venue_line = next(l[3:].strip() for l in lines if l.startswith("## "))
    venue, _, year = venue_line.rpartition(" - ")
    links = dict(re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", path.read_text(encoding="utf-8")))
    url = links.get("Source") or next(iter(links.values()), "")
    return {"title": title.rstrip("."), "venue": venue.strip(), "year": year.strip(), "url": url}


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

src = page.read_text(encoding="utf-8")
out = re.sub(r"<!-- publications:start -->.*?<!-- publications:end -->", lambda _: block, src, flags=re.S)
page.write_text(out, encoding="utf-8")
print(f"{len(papers)} papers, {len(theses)} theses")
