import re
from pathlib import Path
from scripts.soundcloud_svg import tracks,card

p=Path('README.md')
start='## Latest tracks\n'
end='[All my tracks on SoundCloud →]'
before,sep,rest=p.read_text().partition(start)
assert sep and end in rest
tail=rest[rest.index(end):]
items=tracks('radkinz')
if not items:
    raise SystemExit('No verified public uploads found. Retaining existing cards.')
folder=Path('assets/releases')
folder.mkdir(parents=True,exist_ok=True)
lines=[]
for i,t in enumerate(items,1):
    assert re.fullmatch('https://soundcloud.com/radkinz/[a-zA-Z0-9_-]+',t['url'])
    svg=card('radkinz',t,i)
    file=folder/f'track-{i}.svg'
    title=re.sub(r'[^\w .-]', '',t['title']).strip() or 'SoundCloud upload'
    lines.append(f'[![{title}]({file})]({t["url"]})')
    print(t['url'], 'cover embedded' if 'data:image/' in svg else 'play icon')
    file.write_text(svg)
p.write_text(before+start+'\n'+'\n\n'.join(lines)+'\n\n'+tail)
