"""Small, explicit OpenGameArt search and cue provenance checks. No automatic downloads."""

import re
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from .plan import digest, local, read, require, save

SITE = "https://opengameart.org"
KINDS = {"music": 12, "sfx": 13}
WORK = re.compile(r"https://(?:www\.)?opengameart\.org/content/[\w-]+/?")
CREDITS = ("title", "creator", "credit", "license_file", "comparison")


def search_url(kind, terms):
    query = urlencode({"keys": terms, "field_art_type_tid[]": KINDS[kind]})
    return SITE + "/art-search-advanced?" + query


class Results(HTMLParser):
    """Collect work links only in search result titles, never navigation or downloads."""

    def __init__(self):
        super().__init__()
        self.links = {}
        self.in_title = False
        self.href = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "span" and "art-preview-title" in (attributes.get("class") or "").split():
            self.in_title = True
        if tag == "a" and self.in_title:
            url = urljoin(SITE, attributes.get("href") or "")
            if WORK.fullmatch(url):
                self.href = url
                self.label = []

    def handle_data(self, data):
        if self.href:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            title = " ".join("".join(self.label).split())
            if title:
                self.links[self.href] = title
            self.href = None
        if tag == "span":
            self.in_title = False


def find(root, kind, cue_id, refresh=False):
    from .plan import locked
    from .spotting import viewing

    locked(root, "techniques" if kind == "music" else "music")
    viewing(root, kind, complete=False)
    cue = next((q for q in read(root, kind) if q["id"] == cue_id), None)
    require(cue and cue["category"] != "rest", "Choose an active cue")
    terms = cue.get("search")
    require(isinstance(terms, str) and terms.strip(), "Add search terms to the cue")
    url = search_url(kind, terms.strip())
    name = "out/search/" + digest(url)
    if not refresh and (root / (name + ".json")).is_file():
        return read(root, name)
    parser = Results()
    try:
        with urlopen(
            Request(url, headers={"User-Agent": "DocumentaryStudio/1.0"}), timeout=15
        ) as response:
            parser.feed(response.read(3_000_000).decode("utf8", errors="replace"))
            parser.close()
    except OSError as exc:
        raise ValueError(f"OpenGameArt unavailable. Use the cue sheet link {url} ({exc})") from exc
    require(parser.links, f"No work pages found. Shorten the query or check {url}")
    result = {
        "search": url,
        "candidates": [
            {"title": title, "source": page} for page, title in list(parser.links.items())[:6]
        ],
    }
    save(root / (name + ".json"), result)
    return result


def selection(root, row, kind=None):
    from .direction import details

    sid = row["id"]
    require(WORK.fullmatch(row["source"]), f"{sid} needs an OpenGameArt /content/ work page")
    details(row, sid, "why", "license", "review", *CREDITS)
    require(
        row["comparison"].strip().casefold() != row["review"].strip().casefold(),
        f"{sid} compare the alternative separately from the selected excerpt",
    )
    kind = kind or ("sfx" if "music" in row else "music")
    query = search_url(kind, row["search"].strip())
    name = "out/search/" + digest(query)
    require((root / (name + ".json")).is_file(), f"{sid} run find-audio for {kind} first")
    search = read(root, name)
    require(search["search"] == query and any(r["source"] == row["source"]
            for r in search["candidates"]), f"{sid} select a work from this OpenGameArt search")
    proof = local(root, row["license_file"])
    require(
        proof != local(root, row["file"]) and proof.is_file() and proof.stat().st_size,
        f"{sid} save the work page or terms as license_file",
    )
