"""Update only the latest personal upload, preserving the last card on failure."""
from pathlib import Path
import re
from scripts.soundcloud_svg import select, card

profile = Path("README.md")
text = profile.read_text()
heading = "## Latest track\n"
before, sep, rest = text.replace("## Featured track\n", heading).partition(heading)
_, end, tail = rest.partition("[All my tracks on SoundCloud →]")
if not sep or not end:
    raise SystemExit("Unexpected README layout")

track = select("radkinz", mode="recent")
url = track["url"]
if not re.fullmatch(r"https://soundcloud.com/radkinz/[a-zA-Z0-9_-]+", url):
    raise SystemExit("Unexpected uploader")
svg = card("radkinz", track)
file = Path("assets/releases/featured.svg")
if "data:image/" not in svg and f"]({url})" in text and file.exists() and "data:image/" in file.read_text():
    svg = file.read_text()
label = re.sub(r'[^\w .-]', '', track["title"]).strip() or "Listen on SoundCloud"
file.write_text(svg)
profile.write_text(f"{before}{heading}\n[![{label}]({file})]({url})\n\n{end}{tail}")
print(url)
