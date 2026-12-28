"""Public SoundCloud uploads or likes. No login required."""
import base64
import hashlib
from datetime import datetime, timezone
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; SoundCloudProfile/1.0)"}


class Entries(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.image = None
        self.article = False
        self.href = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article":
            self.article = True
        if tag == "a" and (self.article or a.get("itemprop") == "url"):
            self.href = a.get("href")
        if tag == "meta" and a.get("property") == "og:image":
            self.image = a.get("content")

    def handle_data(self, data):
        if self.href and data.strip():
            self.links.append((self.href, data.strip()))
            self.href = None

    def handle_endtag(self, tag):
        if tag == "article":
            self.article = False
        if tag == "a":
            self.href = None


def page(url):
    r = requests.get(url, headers=UA, timeout=6, allow_redirects=False)
    if r.status_code != 200:
        raise ValueError("SoundCloud unavailable")
    return r.content.decode("utf-8", "replace")


def uploads(user, source, mode="recent"):
    liked = mode == "liked"
    found = {}
    def add(url, title, image=None, date=""):
        path = (url or "").removeprefix("https://soundcloud.com")
        if not re.fullmatch("/"+("[a-z0-9_-]+" if liked else re.escape(user))+"/[a-z0-9_-]+", path, re.I):
            return
        if path.split("/")[-1] in ("sets","likes","reposts","tracks","albums","popular-tracks","followers","following","comments","spotlight"):
            return
        if title and title.strip():
            found.setdefault(path, dict(url="https://soundcloud.com"+path,
                                       title=title.strip(), image=image, date=date or ""))
    match = re.search(r"window\.__sc_hydration\s*=\s*", source)
    if match:
        try:
            data, _ = json.JSONDecoder().raw_decode(source[match.end():])
        except ValueError:
            data = []
        for item in data:
            block = item.get("data")
            if not isinstance(block, dict):
                continue
            for track in block.get("collection") or [block]:
                if liked and isinstance(track, dict) and isinstance(track.get("track"), dict):
                    track = track["track"]
                if not isinstance(track, dict) or track.get("kind") != "track":
                    continue
                if track.get("sharing", "public") != "public":
                    continue
                owner = (track.get("user") or {}).get("permalink")
                if not liked and owner and owner.lower() != user:
                    continue
                add(track.get("permalink_url"), track.get("title"),
                    track.get("artwork_url"), track.get("created_at"))
    if not found:
        parser = Entries()
        parser.feed(source)
        for url, title in parser.links:
            add(url, title)
    if liked:
        return list(found.values())[:10]
    return sorted(found.values(), key=lambda t:t["date"], reverse=True)[:3]


def tracks(user, mode="recent"):
    if not re.fullmatch("[a-z0-9_-]{1,50}", user):
        raise ValueError("Invalid account")
    if mode not in ("recent", "liked"):
        raise ValueError("Use recent or liked")
    feed = "likes" if mode == "liked" else "tracks"
    return uploads(user, page(f"https://soundcloud.com/{user}/{feed}"), mode)


def select(user, mode="recent", rank=1, pool=10):
    items = tracks(user, mode)
    if not items:
        raise ValueError("No public tracks")
    if mode == "recent":
        return items[rank-1]
    # Keep the image and click destination in sync within a UTC day.
    day = datetime.now(timezone.utc).date().isoformat()
    seed = hashlib.sha256(f"{user}/{day}".encode()).digest()
    return items[int.from_bytes(seed, "big") % min(len(items), max(1, pool))]


def cover(track):
    try:
        url = track.get("image")
        if not url:
            parser = Entries()
            parser.feed(page(track["url"]))
            url = parser.image
        if not url or not re.fullmatch(r"https://i[0-9]*\.sndcdn\.com/artworks-[\w.-]+", url):
            return ""
        with requests.get(url, timeout=4, stream=True, allow_redirects=False) as r:
            if r.status_code != 200:
                return ""
            data = bytearray()
            for chunk in r.iter_content(16384):
                data.extend(chunk)
                if len(data) > 500000:
                    return ""
        for sig, kind in [(b"\xff\xd8\xff","jpeg"), (b"\x89PNG\r\n\x1a\n","png")]:
            if data.startswith(sig):
                return f"data:image/{kind};base64," + base64.b64encode(data).decode()
    except (requests.RequestException, ValueError):
        pass
    return ""


def card(user, track, index=1, mode="recent"):
    artist = track["url"].split("/")[3]
    caption = f"LIKED BY @{user}  ·  @{artist}" if mode == "liked" else f"SOUNDCLOUD   ·   @{user}"
    title = " ".join(track["title"].split())
    label = html.escape(title[:42].rstrip()+"…" if len(title)>43 else title)
    art = cover(track)
    image = f'<image x="10" y="10" width="90" height="90" xlink:href="{art}"/>' if art else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="690" height="110" viewBox="0 0 690 110">
<title>{html.escape(title)}</title>
<rect width="690" height="110" rx="12" fill="#15171d"/>
<rect x="10" y="10" width="90" height="90" rx="6" fill="#fc6022"/>
<path d="M43 33L76 55L43 77Z" fill="white"/>{image}
<g font-family="Arial, sans-serif"><text x="120" y="39" font-size="14" font-weight="bold" fill="#ff884d">{html.escape(caption)}</text>
<text x="120" y="76" fill="white" font-size="20" font-weight="bold">{label}</text></g>
<path d="M648 45L664 55L648 65Z" fill="#ff884d"/></svg>"""


def generate_svg(user, index=1, mode="recent"):
    return card(user, select(user, mode, index), index, mode)


if __name__ == "__main__":
    path = Path(os.getenv("SVG_PATH", "assets/soundcloud.svg"))
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(generate_svg(os.environ["SOUNDCLOUD_USERNAME"].strip().lower(), mode=os.getenv("SOUNDCLOUD_MODE", "recent")), encoding="utf-8")
