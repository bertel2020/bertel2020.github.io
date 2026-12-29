"""One chronological source for the news archive, feeds and promotion drafts."""
import datetime as dt
import json
from email.utils import format_datetime
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = Path(__file__).resolve().parents[1] / 'data'


def stories():
    editorial = json.loads((DATA / 'news.json').read_text())
    generated = DATA / 'zeitarchiv-news.json'
    if not generated.exists():
        return editorial
    versions = {s.get('version') for s in editorial if s.get('component') == 'app'}
    return editorial + [s for s in json.loads(generated.read_text()) if s['version'] not in versions]


def release_archive(repos):
    archive = DATA / 'releases.json'
    releases = json.loads(archive.read_text()) if archive.exists() else {}
    for repo in repos:
        rel = repos.get(repo, {}).get('release')
        if rel:
            entry = releases.setdefault(rel['html_url'], {})
            entry.update(repo=repo, tag=rel['tag_name'], published=rel['published_at'])
    return releases


def release_notes(releases):
    path = DATA / 'release-notes.json'
    notes = json.loads(path.read_text()) if path.exists() else {}
    for entry in releases.values():
        # Older model-generated summaries have no matching source excerpts.
        pair = entry.get('excerpts')
        if isinstance(pair, dict) and all(isinstance(pair.get(lang), str) and pair[lang].strip()
                                          for lang in ('de', 'en')):
            version = notes.setdefault(entry['repo'], {}).setdefault(entry['tag'], {})
            for lang in ('de', 'en'):
                if not version.get(lang):
                    version[lang] = pair[lang]
    return notes


def update_history(repo, lang, repos):
    """Use the same editorial notes as News, including older versions in local builds."""
    data = repos.get(repo, {})
    if repo == 'HA-Apps':
        changelog = 'CHANGELOG.de.md' if lang == 'de' else 'CHANGELOG.md'
        url = f'https://github.com/bertel2020/HA-Apps/blob/main/zeitarchiv/{changelog}'
        versions = {
            story['version']: (story[lang][1], story.get('update', {}).get(lang, ''),
                               f'{url}#{story["version"].replace(".", "")}---{story["published"][:10]}')
            for story in stories()
            if story.get('component') == 'app' and story.get('version')
        }
        latest = data.get('app_version')
    else:
        releases = release_archive(repos)
        notes = release_notes(releases).get(repo, {})
        urls = {entry['tag']: url for url, entry in releases.items() if entry['repo'] == repo}
        for tag in notes:
            urls.setdefault(tag, f'https://github.com/bertel2020/{repo}/releases/tag/{tag}')
        versions = {
            tag: (notes.get(tag, {}).get(lang, ''), notes.get(tag, {}).get('update', {}).get(lang, ''), url)
            for tag, url in urls.items()
        }
        latest = data.get('release', {}).get('tag_name')
    if not latest:
        return []
    if latest not in versions:
        versions[latest] = ('', '', url if repo == 'HA-Apps' else data['release']['html_url'])

    def number(tag):
        parts = tag.removeprefix('v').split('.')
        return tuple(map(int, parts)) if len(parts) == 3 and all(p.isdecimal() for p in parts) else ()

    return [(tag, *versions[tag]) for tag in sorted(versions, key=number, reverse=True)
            if number(tag) and number(tag) <= number(latest)]


def entries(lang, projects, repos):
    items = []
    for story in stories():
        title, summary = story[lang]
        update = story.get('update', {}).get(lang, '')
        items.append((story['published'], story['id'], title, summary, story['path'],
                      update, story.get('project', ''), story.get('component', '')))
    by_repo = {r: p for p in projects for r in p['repos']}
    releases = release_archive(repos)
    notes = release_notes(releases)
    for url, rel in releases.items():
        repo = rel['repo']
        if repo not in by_repo:
            continue
        p = by_repo[repo]
        name = p.get('name_' + lang, p['name'])
        component = ''
        if len(p['repos']) > 1:
            component = 'app' if repo == 'HA-Apps' else 'integration'
            name += ' ' + component.title()
        title = f"{name} {rel['tag']}"
        note = notes.get(repo, {}).get(rel['tag'], {})
        summary = note.get(lang, '')
        update = note.get('update', {}).get(lang, '')
        items.append((rel['published'], url, title, summary, 'projects/' + p['id'] + '.html', update, p['id'], component))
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
    update_label = 'Beim Update' if de else 'When updating'
    release_label = 'Versionshinweise' if de else 'Release notes'
    for index, (stamp, uid, headline, summary, path, update, project, component) in enumerate(entries(lang, projects, repos)):
        published = dt.datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        release = uid.startswith('https://github.com/')
        link = uid if release else base + path
        if component == 'app' and not release:
            link = base + 'news.html#' + uid
        description_text = summary or release_label
        if update:
            description_text += f' {update_label}: {update}'
        if index < 50:
            item = ET.SubElement(channel, 'item')
            for key, value in dict(title=headline, description=description_text, link=link,
                                   pubDate=format_datetime(published, usegmt=True)).items():
                ET.SubElement(item, key).text = value
            ET.SubElement(item, 'guid', isPermaLink='false').text = uid if release else base+'news.html#'+uid
        day = published.strftime('%d.%m.%Y' if de else '%Y-%m-%d')
        action = f'<a href="{escape(uid)}">{release_label} ↗</a>' if release else ''
        if component == 'app' and not release:
            changelog = 'CHANGELOG.de.md' if de else 'CHANGELOG.md'
            action = f'<a href="https://github.com/bertel2020/HA-Apps/blob/main/zeitarchiv/{changelog}">{release_label} ↗</a>'
        anchor = '' if release else f' id="{escape(uid)}"'
        text = f'<p>{escape(summary)}</p>' if summary else ''
        if update:
            text += f'<p class="release-update"><strong>{update_label}</strong> {escape(update)}</p>'
        attributes = f' data-project="{escape(project)}" data-component="{component}"' if project else ''
        if project and (release or component == 'app'):
            target = 'update-check' + ('-' + component if component else '')
            label = 'Update prüfen' if de else 'Check for updates'
            check = f'<a href="{escape(path)}#{target}">{label}</a>'
            action = f'<div class="story-actions">{check}{action}</div>'
        rows.append(f'''<article class="story"{anchor}{attributes}><time datetime="{escape(stamp)}">{day}</time>
<div><h2><a href="{escape(path)}">{escape(headline)}</a></h2>{text}</div>{action}</article>''')
    ET.ElementTree(rss).write(out/'rss.xml', encoding='utf-8', xml_declaration=True)
    label = 'RSS abonnieren' if de else 'Subscribe via RSS'
    options = []
    for project in sorted(projects, key=lambda p: p.get('name_' + lang, p['name']).casefold()):
        name = project.get('name_' + lang, project['name'])
        components = ' data-components' if len(project['repos']) > 1 else ''
        options.append(f'<option value="{escape(project["id"])}"{components}>{escape(name)}</option>')
    filters = f"""<form id="news-filters" class="news-filters" hidden>
<label>{'Projekt' if de else 'Project'}
<select name="project">
<option value="">{'Alle Projekte' if de else 'All projects'}</option>
{''.join(options)}
</select></label>
<label hidden>{'Komponente' if de else 'Component'}
<select name="component">
<option value="">{'App und Integration' if de else 'App and integration'}</option>
<option value="app">App</option>
<option value="integration">Integration</option>
</select></label>
<label class="update-filter"><input type="checkbox" name="updates" value="1">
{'Nur mit Update-Hinweis' if de else 'Only with update instructions'}</label>
<button type="reset" class="btn btn-outline">{'Zurücksetzen' if de else 'Reset'}</button>
</form>
<p id="news-status" role="status" hidden></p>"""
    return title, description, f'''<section class="wrap insight-top"><div class="insight-heading">
<div><h1>{title}</h1><p>{description}</p></div><a class="btn" href="rss.xml">{label}</a></div>
{filters}
{''.join(rows)}</section>'''
