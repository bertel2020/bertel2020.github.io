"""One chronological source for the news archive, feeds and promotion drafts."""
import datetime as dt
import json
from email.utils import format_datetime
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = Path(__file__).resolve().parents[1] / 'data'


def entries(lang, projects, repos):
    items = []
    for story in json.loads((DATA / 'news.json').read_text()):
        title, summary = story[lang]
        items.append((story['published'], story['id'], title, summary, story['path']))
    archive = DATA / 'releases.json'
    releases = json.loads(archive.read_text()) if archive.exists() else {}
    by_repo = {r: p for p in projects for r in p['repos']}
    for repo in by_repo:
        rel = repos.get(repo, {}).get('release')
        if rel:
            releases[rel['html_url']] = dict(repo=repo, tag=rel['tag_name'], published=rel['published_at'])
    for url, rel in releases.items():
        repo = rel['repo']
        if repo not in by_repo:
            continue
        p = by_repo[repo]
        name = p.get('name_' + lang, p['name'])
        if len(p['repos']) > 1:
            name += ' App' if repo == 'HA-Apps' else ' Integration'
        title = f"{name} {rel['tag']}"
        items.append((rel['published'], url, title, p[lang]['description'], 'projects/' + p['id'] + '.html'))
    return sorted(items, reverse=True)


def render(out, base, lang, projects, repos):
    de = lang == 'de'
    title = 'Projektneuigkeiten' if de else 'Project news'
    description = 'Meldungen und stabile Releases für Home Assistant' if de else 'News and stable releases for Home Assistant'
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    for key, value in dict(title=title + ' · Roberto Martins', link=base+'news.html',
                           description=description, language=lang).items():
        ET.SubElement(channel, key).text = value
    rows = []
    for index, (stamp, uid, headline, summary, path) in enumerate(entries(lang, projects, repos)):
        published = dt.datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        release = uid.startswith('https://github.com/')
        link = uid if release else base + path
        if index < 50:
            item = ET.SubElement(channel, 'item')
            for key, value in dict(title=headline, description=summary, link=link,
                                   pubDate=format_datetime(published, usegmt=True)).items():
                ET.SubElement(item, key).text = value
            ET.SubElement(item, 'guid', isPermaLink='false').text = uid if release else base+'news.html#'+uid
        day = published.strftime('%d.%m.%Y' if de else '%Y-%m-%d')
        action = f'<a href="{escape(uid)}">Release ↗</a>' if release else ''
        anchor = '' if release else f' id="{escape(uid)}"'
        rows.append(f'''<article class="story"{anchor}><time datetime="{escape(stamp)}">{day}</time>
<div><h2><a href="{escape(path)}">{escape(headline)}</a></h2><p>{escape(summary)}</p></div>{action}</article>''')
    ET.ElementTree(rss).write(out/'rss.xml', encoding='utf-8', xml_declaration=True)
    label = 'RSS abonnieren' if de else 'Subscribe via RSS'
    return title, description, f'''<section class="wrap insight-top"><div class="insight-heading">
<div><h1>{title}</h1><p>{description}</p></div><a class="btn" href="rss.xml">{label}</a></div>
{''.join(rows)}</section>'''
