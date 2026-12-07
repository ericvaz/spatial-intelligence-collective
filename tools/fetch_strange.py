"""Fetch the pieces STRANGE has published into content/strange.json.

STRANGE is published on TMU Libraries' Open Journal Systems at
https://journals.library.torontomu.ca/index.php/strange. The journal's Atom feed lists
the pieces of the current issue with author, title, link and date; the SIC site lists
them under the cover on the home page and on strange/, each opening on the journal.

Run by the "STRANGE feed" GitHub workflow every few hours, then tools/build_site.py.
The file is only rewritten when the list of pieces changes, so an unchanged feed leaves
no diff and no commit. If the journal cannot be reached, the last good list is kept.
"""
import datetime
import json
import os
import urllib.request
import xml.etree.ElementTree as ET

JOURNAL = 'https://journals.library.torontomu.ca/index.php/strange'
FEED = f'{JOURNAL}/gateway/plugin/WebFeedGatewayPlugin/atom'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'content', 'strange.json')
A = '{http://www.w3.org/2005/Atom}'


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'spatialintelligence.network site builder'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def posts_from(xml):
    root = ET.fromstring(xml)
    out = []
    for entry in root.iter(A + 'entry'):
        title = ' '.join((entry.findtext(A + 'title') or '').split())
        link = entry.find(A + 'link[@rel="alternate"]')
        if link is None:
            link = entry.find(A + 'link')
        url = (link.get('href') if link is not None else '') or (entry.findtext(A + 'id') or '').strip()
        if not title or not url:
            continue
        names = [(a.findtext(A + 'name') or '').strip() for a in entry.findall(A + 'author')]
        names = [n for n in names if n]
        author = ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else (names[0] if names else '')
        date = (entry.findtext(A + 'published') or entry.findtext(A + 'updated') or '')[:10]
        out.append({'title': title, 'author': author, 'url': url, 'date': date})
    out.sort(key=lambda p: p['date'], reverse=True)   # stable: same-day pieces keep the journal's order
    return out


def main():
    try:
        posts = posts_from(fetch(FEED))
    except Exception as e:  # keep the last good list if the journal is unreachable; try again next run
        print(f'::warning::STRANGE feed not updated: {e}')
        return
    if not posts:
        print('::warning::STRANGE feed returned no pieces; keeping the last list')
        return
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if old.get('posts') == posts and old.get('source') == FEED:
        print(f'STRANGE feed unchanged ({len(posts)} pieces)')
        return
    data = {'source': FEED, 'updated': datetime.date.today().isoformat(), 'posts': posts}
    with open(OUT, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'STRANGE feed updated: {len(posts)} pieces')


if __name__ == '__main__':
    main()
