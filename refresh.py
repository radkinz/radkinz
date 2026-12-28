import random
import re
import sys
from pathlib import Path

p = Path("README.md")
text = p.read_text()
heading = "## Featured track\n"
before, sep, rest = text.partition(heading)
initial = not sep
if initial:
    before, sep, rest = text.partition("## Latest tracks\n")
body, end, tail = rest.partition("[All my tracks on SoundCloud →]")
if not sep or not end:
    raise SystemExit("Unexpected README format")
folder = Path("assets/releases")
if initial:
    choices = re.findall(r'^\[!\[.*?\]\(assets/releases/track-\d+\.svg\)\]\(https://soundcloud\.com/radkinz/[\w-]+\)$', body, re.M)
    if not choices:
        raise SystemExit("No existing cards")
    line = random.choice(choices)
    src = Path(re.search(r'assets/releases/track-\d+\.svg', line).group())
    svg = src.read_text()
    line = line.replace(str(src), "assets/releases/featured.svg")
else:
    from scripts.soundcloud_svg import tracks, card
    items = tracks("radkinz")
    options = [t for t in items if f"({t['url']})" not in body]
    if not options:
        sys.exit("No different upload available") if not items else sys.exit(0)
    t = random.choice(options)
    if not re.fullmatch(r'https://soundcloud.com/radkinz/[a-zA-Z0-9_-]+', t["url"]):
        raise SystemExit("Unexpected track URL")
    svg = card("radkinz", t, 1)
    label = re.sub(r'[^\w .-]', '', t["title"]).strip() or "SoundCloud upload"
    line = f'[![{label}](assets/releases/featured.svg)]({t["url"]})'
svg = re.sub(r'>0[123]  /  SOUNDCLOUD', '>SOUNDCLOUD', svg)
(folder / "featured.svg").write_text(svg)
p.write_text(before + heading + "\n" + line + "\n\n" + end + tail)
print(line)
