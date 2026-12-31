"""Publish paired, verbatim release excerpts from the project's tagged changelogs."""
import json
import re
from urllib.error import URLError

import collect_insights
import news
import refresh

from check_release import app_story, bullets, changelog_paths, select_excerpts, version_section


def update_app_news():
    snapshot = news.DATA / 'snapshot.json'
    archive = news.DATA / 'zeitarchiv-news.json'
    if not snapshot.exists():
        return
    app = json.loads(snapshot.read_text())['repos'].get('HA-Apps', {})
    latest = app.get('app_version', '')
    if not re.fullmatch(r'\d+\.\d+\.\d+', latest):
        return
    existing = [s for s in news.stories() if s.get('component') == 'app' and s.get('version')]
    known = {s['version'] for s in existing}
    if latest in known:
        return
    base = f"https://raw.githubusercontent.com/{collect_insights.OWNER}/HA-Apps/{app.get('branch', 'main')}/"
    documents = {lang: refresh.request(base + path).decode('utf-8')
                 for lang, path in changelog_paths('HA-Apps').items()}
    generated = json.loads(archive.read_text()) if archive.exists() else []
    number = lambda value: tuple(map(int, value.split('.')))
    floor = max((number(v) for v in known if number(v) <= number(latest)), default=number(latest))
    for version in re.findall(r'(?m)^## +(\d+\.\d+\.\d+) +[-–] ', documents['de']):
        if version in known or not floor <= number(version) <= number(latest):
            continue
        try:
            generated.append(app_story(version, documents))
            known.add(version)
        except ValueError as error:
            print(f'::warning::Zeitarchiv {version}: {error}')
    archive.write_text(json.dumps(generated, ensure_ascii=False, indent=2) + '\n')


def audi_commit_excerpts(tag, body, sections):
    """Older Audi releases list commits instead of quoting the tagged changelog."""
    base = f'https://github.com/{collect_insights.OWNER}/HA-audi_connect'
    version = re.escape(tag.removeprefix('v'))
    header = rf'^# \[{version}\]\({re.escape(base)}/compare/v\d+\.\d+\.\d+\.\.\.{re.escape(tag)}\)'
    if not re.search(header, body, re.M):
        return None
    titles = re.findall(
        rf'(?m)^\* (.+?) \(\[[0-9a-f]+\]\({re.escape(base)}/commit/[0-9a-f]{{40}}\)\) *$',
        body,
    )
    # Match the entire topic label, never a partial word or a footer link.
    supported = []
    for _, _, text in bullets(sections['en']):
        topic = re.match(r'^\*\*(.+?):\*\* ', text)
        if topic and any(re.search(rf'\b{re.escape(topic[1])}\b', title, re.I) for title in titles):
            supported.append('- ' + text)
    return select_excerpts('\n'.join(supported), sections)


def excerpts(repo, tag, body):
    if not re.fullmatch(r'v?\d+\.\d+\.\d+', tag):
        return None
    base = f'https://raw.githubusercontent.com/{collect_insights.OWNER}/{repo}/{tag}/'
    sections = {}
    for lang, path in changelog_paths(repo).items():
        markdown = refresh.request(base + path).decode('utf-8')
        sections[lang] = version_section(markdown, tag)
    pair = select_excerpts(body, sections)
    if not pair and repo == 'HA-audi_connect':
        return audi_commit_excerpts(tag, body, sections)
    return pair


def main():
    try:
        update_app_news()
    except (OSError, UnicodeError) as error:
        print(f'::warning::Zeitarchiv changelogs unavailable ({type(error).__name__})')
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
