"""Generate reviewable plain-text drafts outside the public Pages directory."""
import json
import os
from pathlib import Path
import news

projects = json.loads((news.DATA/'projects.json').read_text())
repos = json.loads((news.DATA/'snapshot.json').read_text())['repos']
base = os.getenv('SITE_URL', 'https://bertel2020.github.io').rstrip('/') + '/'
out = news.DATA.parent/'promotion'
out.mkdir(exist_ok=True)
for lang, prefix in [('de', ''), ('en', 'en/')]:
    root = base + prefix
    drafts = []
    for stamp, uid, title, summary, path, update, _, _ in news.entries(lang, projects, repos)[:10]:
        source = '\n' + uid if uid.startswith('https://') else ''
        if update:
            summary += '\n' + update
        drafts.append(f'{title}\n\n{summary}\n{root}{path}{source}\n\n#HomeAssistant #OpenSource')
    (out/f'posts-{lang}.txt').write_text('\n\n---\n\n'.join(drafts)+'\n')
    label = 'Alle Projekte' if lang == 'de' else 'All projects'
    links = [f"### {repo}\n\n[{p.get('name_'+lang,p['name'])}]({root}projects/{p['id']}.html) · [{label}]({root}) · [RSS]({root}rss.xml)"
             for p in projects for repo in p['repos']]
    (out/f'readme-{lang}.md').write_text('\n\n'.join(links)+'\n')
