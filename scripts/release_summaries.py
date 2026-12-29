"""Publish paired, verbatim release excerpts from the project's tagged changelogs."""
import json
import re
from urllib.error import URLError

import collect_insights
import news
import refresh

# Each repository publishes the other language alongside its default changelog.
ENGLISH_DEFAULT = {'HA-Zeitarchiv', 'HA-Housekeeper', 'HA-Enocean-Eltako',
                   'HA-TPLink_Switch', 'HA-Device-Proxy'}
SECTIONS = {'neu': 'new', 'new': 'new', 'geändert': 'changed', 'changed': 'changed',
            'behoben': 'fixed', 'korrigiert': 'fixed', 'fixed': 'fixed',
            'wichtig': 'important', 'important': 'important'}


def changelog_paths(repo):
    prefix = 'device_proxy/' if repo == 'HA-Device-Proxy' else ''
    default = prefix + 'CHANGELOG.md'
    if repo in ENGLISH_DEFAULT:
        return {'de': prefix + 'CHANGELOG.de.md', 'en': default}
    return {'de': default, 'en': prefix + 'CHANGELOG.en.md'}


def version_section(markdown, tag):
    version = re.escape(tag.removeprefix('v'))
    matches = re.findall(r'(?ms)^## +v?' + version + r'(?=\s|$)[^\n]*\n(.*?)(?=^## +|\Z)', markdown)
    return matches[0] if len(matches) == 1 else ''


def bullets(markdown):
    """Match complete bullets by section, position and nesting. Never cut a sentence."""
    section = ''
    rows = []
    for line in markdown.splitlines():
        heading = re.fullmatch(r'#{3,4}\s+(.+)|\*\*(.+)\*\*', line.strip())
        if heading:
            label = next(value for value in heading.groups() if value)
            section = SECTIONS.get(label.strip(' ⚠️:').casefold(), '')
            continue
        item = re.match(r'^( *)[-*] +(.+)', line)
        if item:
            rows.append((section, len(item[1]), item[2]))
        elif line.strip() and rows and line.startswith(' '):
            key, depth, text = rows[-1]
            rows[-1] = (key, depth, text + ' ' + line.strip())
    return rows


def plain(text):
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    return ' '.join(text.replace('**', '').replace('`', '').split())


def select_excerpts(body, sections):
    de, en = (bullets(sections[lang]) for lang in ('de', 'en'))
    if not de or [(s, d) for s, d, _ in de] != [(s, d) for s, d, _ in en]:
        return None
    source = {plain(row[2]) for row in bullets(body)}
    for index, (left, right) in enumerate(zip(de, en)):
        if not left[0]:
            continue
        if index + 1 < len(de) and de[index + 1][1] > left[1]:
            continue
        german, english = plain(left[2]), plain(right[2])
        if german not in source and english not in source:
            continue
        if german.casefold() == english.casefold() or re.findall(r'\d+', german) != re.findall(r'\d+', english):
            continue
        if any(not 45 <= len(text) <= 320 or re.search(r'[<>]|https?://|\[|\]|\*\*', text)
               or re.match(r'(?i)^(auch|also|dazu|damit|this|that|it|sie|diese[rs]?|es)\b', text)
               for text in (german, english)):
            continue
        if left[1] and index and de[index - 1][1] < left[1]:
            headings = [re.match(r'^\*\*(.+?)\*\*', row[2]) for row in (de[index - 1], en[index - 1])]
            labels = [heading[1].removeprefix('Panel: ').rstrip(':') if heading else ''
                      for heading in headings]
            if all(label and len(label) <= 55 and not re.search(r'[.!?()]', label) for label in labels) \
                    and ':' not in german and ':' not in english:
                labels = [label.rstrip(':') for label in labels]
                german = labels[0] + ': ' + german
                english = labels[1] + ': ' + english
        if max(len(german), len(english)) > 320:
            continue
        return {'de': german, 'en': english}
    return None


def excerpts(repo, tag, body):
    if not re.fullmatch(r'v?\d+\.\d+\.\d+', tag):
        return None
    base = f'https://raw.githubusercontent.com/{collect_insights.OWNER}/{repo}/{tag}/'
    sections = {}
    for lang, path in changelog_paths(repo).items():
        markdown = refresh.request(base + path).decode('utf-8')
        sections[lang] = version_section(markdown, tag)
    return select_excerpts(body, sections)


def main():
    archive = news.DATA / 'releases.json'
    entries = json.loads(archive.read_text())
    notes = news.release_notes(entries)
    pending = {}
    for url, entry in entries.items():
        repo, tag = entry['repo'], entry['tag']
        version = notes.get(repo, {}).get(tag, {})
        if not all(version.get(lang) for lang in ('de', 'en')):
            pending.setdefault(repo, set()).add(url)

    for repo, urls in pending.items():
        try:
            releases = collect_insights.releases(repo)
        except (URLError, ValueError, OSError) as error:
            print(f'::warning::{repo}: release fetch failed ({type(error).__name__})')
            continue
        for release in releases:
            url = release.get('html_url')
            body = release.get('body') or ''
            if url not in urls or release.get('prerelease') or not body.strip():
                continue
            tag = entries[url]['tag']
            if release.get('tag_name') != tag:
                continue
            try:
                pair = excerpts(repo, tag, body)
            except (OSError, UnicodeError):
                pair = None
            if not pair:
                print(f'::warning::{repo} {tag}: no matching bilingual excerpts')
                continue
            entries[url]['excerpts'] = pair
            entries[url].pop('summary', None)
            print(f'Paired release excerpts for {repo} {tag}')
            archive.write_text(json.dumps(entries, ensure_ascii=False, sort_keys=True, indent=2) + '\n')


if __name__ == '__main__':
    main()
