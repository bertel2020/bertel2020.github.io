"""Generate bilingual static HTML. No external runtime dependencies."""
import hashlib, datetime, html, json, os, pathlib, shutil, struct
from urllib.parse import quote
import insights, news
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'dist'
JS_VERSION = hashlib.sha256((ROOT/'assets/site.js').read_bytes()).hexdigest()[:12]
CSS_VERSION = hashlib.sha256((ROOT/'assets/style.css').read_bytes()).hexdigest()[:12]
PROJECTS=json.loads((ROOT/'data/projects.json').read_text())
TROUBLESHOOTING=json.loads((ROOT/'data/troubleshooting.json').read_text())
SNAP=json.loads((ROOT/'data/snapshot.json').read_text())
REPOS=SNAP['repos']
BASE=os.getenv('SITE_URL','https://bertel2020.github.io').rstrip('/')
GH='https://github.com/bertel2020'
def esc(value):return html.escape(str(value),quote=True)
def t(lang,de,en):return de if lang=='de' else en
def name(p,l):return p.get('name_en',p['name']) if l=='en' else p['name']
def folder(l):return '' if l=='de' else 'en/'
def kind(p,l):return {'app':t(l,'App','App'),'integration':t(l,'Integration','Integration'),'bundle':t(l,'App + Integration','App + integration')}[p['kind']]
def date(v,l):
    if not v:return '—'
    d=datetime.date.fromisoformat(v[:10])
    return d.strftime('%d.%m.%Y' if l=='de' else '%Y-%m-%d')
def meta(p,l):
    repo=REPOS.get(p['repos'][-1],{})
    return f"{repo['stars']} ★" if 'stars' in repo else ''
def image(p,l):
    f=f"images/{p['id']}-{l}.png"
    return f if (ROOT/'assets'/f).exists() else None
def nav(l,root,other):
    home=root+folder(l)+'index.html'
    return f'<header class="site-header"><div class="wrap nav"><a class="brand" href="{home}"><span class="brand-mark" aria-hidden="true">b</span><span>bertel2020<small>Home Assistant Projects</small></span></a><nav class="navlinks" aria-label="{t(l,"Navigation","Navigation")}"><a class="desktop" href="{home}#projects">{t(l,"Projekte","Projects")}</a><a class="desktop" href="{home}#releases">Releases</a><a href="{root+folder(l)}news.html">News</a><a class="insight-nav" href="{root+folder(l)}insights.html">Insights</a><a class="desktop" href="{GH}" target="_blank" rel="noopener">GitHub ↗</a><a class="lang" href="{other}" hreflang="{t(l,"en","de")}" aria-label="{t(l,"English","Deutsch")}">{t(l,"EN","DE")}</a></nav></div></header>'
def support(l, root):
    title = t(l, 'Projekte unterstützen', 'Support the projects')
    message = t(l, 'Wenn dir eine meiner Apps oder Integrationen im Alltag hilft, kannst du die Weiterentwicklung mit einer freiwilligen Spende unterstützen.',
                'If you find one of my apps or integrations useful, you can support its development with a voluntary donation.')
    return f"""<section class="support wrap" id="support" aria-labelledby="support-title">
<div><h2 id="support-title">{title}</h2><p>{message}</p></div>
<div class="support-links">
<a href="https://buymeacoffee.com/bertel2020"><img src="{root}assets/support/buymeacoffee.svg" width="20" height="20" alt="">Buy Me a Coffee ↗</a>
<a href="https://ko-fi.com/bertel2020"><img src="{root}assets/support/kofi.svg" width="20" height="20" alt="">Ko-fi ↗</a>
<a href="https://paypal.me/RobertoMartins"><img src="{root}assets/support/paypal.svg" width="20" height="20" alt="">PayPal ↗</a>
</div></section>"""

def footer(l,root):
    return f'<footer class="site-footer"><div class="wrap footer-in"><span>© Roberto Martins · {t(l,"Unabhängige Open-Source-Projekte für Home Assistant","Independent open-source projects for Home Assistant")}</span><a href="#support">{t(l,"Unterstützen","Support")}</a><a href="{root+folder(l)}rss.xml">RSS</a><a href="{GH}">GitHub · bertel2020 ↗</a><span>{t(l,"Keine offizielle Home-Assistant-Website.","Not an official Home Assistant website.")}</span></div></footer>'
def url(path):
    return BASE+'/'+path.removesuffix('index.html')
def page(l,title,desc,path,otherpath,root,body,og_image=None):
    canonical=url(path)
    otherurl=url(otherpath)
    schema={'@context':'https://schema.org','@type':'CollectionPage' if 'projects/' not in path else 'WebPage',
            'name':title,'description':desc,'url':canonical,'inLanguage':l,
            'author':{'@type':'Person','name':'Roberto Martins','url':GH}}
    if 'projects/' in path:
        schema['mainEntity']={'@type':'SoftwareSourceCode','name':title.split(' |')[0],
            'codeRepository':[GH+'/'+r for p in PROJECTS if path.endswith('/'+p['id']+'.html') for r in p['repos']]}
    structured=json.dumps(schema,ensure_ascii=False).replace('<',r'\u003c')
    image_meta=f'<meta property="og:image" content="{esc(BASE+"/assets/"+og_image)}">' if og_image else ''
    return f'''<!doctype html>
<html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{esc(desc)}"><meta name="theme-color" content="#10343a"><title>{esc(title)}</title>
<link rel="canonical" href="{esc(canonical)}"><link rel="alternate" hreflang="{l}" href="{esc(canonical)}"><link rel="alternate" hreflang="{t(l,"en","de")}" href="{esc(otherurl)}"><link rel="alternate" hreflang="x-default" href="{esc(canonical if l=="de" else otherurl)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(canonical)}"><meta property="og:type" content="website">{image_meta}
<link rel="alternate" type="application/rss+xml" title="Home Assistant · Roberto Martins" href="{esc(BASE+'/'+folder(l))}rss.xml">
<meta property="og:locale" content="{t(l,'de_DE','en_GB')}"><meta property="og:site_name" content="Roberto Martins · Home Assistant"><meta name="twitter:card" content="{'summary_large_image' if og_image else 'summary'}">
<script type="application/ld+json">{structured}</script>
<link rel="icon" href="{root}favicon.ico" sizes="any">
<link rel="stylesheet" href="{root}assets/style.css?v={CSS_VERSION}"><script defer src="{root}assets/site.js?v={JS_VERSION}"></script></head><body><a class="skip" href="#main">{t(l,"Zum Inhalt","Skip to content")}</a>{nav(l,root,root+otherpath)}<main id="main">{body}{support(l,root)}</main>{footer(l,root)}</body></html>'''
def compatibility(project):
    info = project['installation']
    integration = REPOS.get(project['repos'][-1], {}).get('requirements', {})
    app = REPOS.get(project['repos'][0], {}).get('requirements', {})
    minimum = integration.get('minimum_ha', info.get('minimum_ha', ''))
    architectures = app.get('architectures', info.get('architectures', []))
    return minimum, architectures


def compatibility_form(lang):
    return f"""<details class="compatibility panel" hidden>
<summary>{t(lang, 'Kompatibilität prüfen', 'Check compatibility')}<span id="compatibility-status" role="status" hidden></span></summary>
<form id="compatibility">
<div class="compatibility-fields">
<label>{t(lang, 'Home-Assistant-Version', 'Home Assistant version')}
<input name="version" placeholder="2026.12.0" maxlength="24" autocomplete="off" spellcheck="false" aria-describedby="compatibility-help"></label>
<label>{t(lang, 'Installationsart', 'Installation type')}
<select name="installation">
<option value="">{t(lang, 'Unbekannt', 'Unknown')}</option>
<option value="os">Home Assistant OS</option>
<option value="container">Home Assistant Container</option>
<option value="supervised">Home Assistant Supervised</option>
<option value="core">Home Assistant Core</option>
</select></label>
<label>{t(lang, 'Prozessorarchitektur', 'Processor architecture')}
<select name="architecture">
<option value="">{t(lang, 'Unbekannt', 'Unknown')}</option>
<option>amd64</option><option>aarch64</option><option>armv7</option><option>armhf</option><option>i386</option>
</select></label>
<button type="reset" class="btn btn-outline">{t(lang, 'Zurücksetzen', 'Reset')}</button>
</div>
<p id="compatibility-help">{t(lang, 'Die Auswahl bleibt in diesem Browser. Prüfe die passende Hardware auf der Projektseite.', 'Your choices stay in this browser. Check hardware requirements on the project page.')}</p>
</form></details>"""


def project_mark(project, root, detail=False):
    for variant in (('logo', 'icon') if detail else ('icon',)):
        path = f"brands/{project['id']}-{variant}.png"
        if (ROOT / 'assets' / path).is_file():
            return f'<img class="project-{variant}" src="{root}assets/{path}" alt="">'
    initials = ''.join(word[0] for word in project['name'].split()[:2]).upper()
    return f'<div class="project-mark" style="--accent:{project["color"]}">{esc(initials)}</div>'


def card(p,l,root,featured=False):
    detail=f"projects/{p['id']}.html"
    src=image(p,l) if featured else None
    cover=f'<div class="card-image"><img src="{root}assets/{src}" alt="{esc(name(p,l))} – {t(l,"echter Screenshot","actual screenshot")}" loading="lazy"></div>' if src else ''
    mark = project_mark(p, root)
    matches = ''
    attributes = ''
    if not featured:
        minimum, architectures = compatibility(p)
        attributes = f'data-project="" data-category="{p["category"]}" data-minimum="{esc(minimum)}" data-architectures="{esc(" ".join(architectures))}" data-kind="{p["kind"]}"'
        other = t(l, 'en', 'de')
        alternate = ' '.join((name(p, other), kind(p, other), p[other]['description']))
        attributes += f' data-alternate="{esc(alternate)}"'
        entries = p[l].get('search', []) + [{'text': feature} for feature in p[l]['features']]
        translations = p[other].get('search', []) + [{'text': feature} for feature in p[other]['features']]
        for entry, translated in zip(entries, translations, strict=True):
            keywords = ' '.join((entry.get('keywords', ''), translated['text'], translated.get('keywords', '')))
            matches += f'<p class="search-match" data-keywords="{esc(keywords)}" hidden>{esc(entry["text"])}</p>'
        matches += '<div class="compatibility-result" hidden></div>'
    return f'''<article class="card" {attributes}>{cover}<div class="card-body">{mark}<div class="kicker">{esc(kind(p,l))}</div><h3><a href="{detail}">{esc(name(p,l))}</a></h3><p>{esc(p[l]['description'])}</p>{matches}<div class="card-footer"><span class="meta">{esc(meta(p,l))}</span><span class="card-action">{t(l,"Projekt ansehen","View project")} →</span></div></div></article>'''
def media(p,l,root):
    cards = []
    for item in p.get('media', []):
        url = item.get('url_'+l, item.get('url'))
        video = url.startswith('https://www.youtube.com/watch?v=')
        label = t(l,'Video ansehen','Watch video') if video else t(l,'Öffnen','Open')
        preview = insights.thumbnail(root, url.split('=')[-1]) if video else ''
        guide = ''
        if item.get('guide'):
            guide = f'<a class="guide" href="{esc(item["guide"])}">{t(l,"Anleitung","Guide")} ↗</a>'
        cards.append(f"""<article class="media">
<a href="{esc(url)}">{preview}<small>{esc(item['name'])} · {esc(name(p,l))}</small>
<strong>{esc(item[l])}</strong><span>{label} ↗</span></a>{guide}</article>""")
    return ''.join(cards)

def home(l):
    root='../' if l=='en' else ''
    other='index.html' if l=='en' else 'en/index.html'
    title=t(l,'Open Source für dein Smart Home','Open source for your smart home')
    categories=[('all',t(l,'Alle','All')),('system',t(l,'System','System')),('energy',t(l,'Energie & Daten','Energy & data')),('connect',t(l,'Netzwerk & Gateways','Network & gateways')),('climate',t(l,'Klima & Wasser','Climate & water')),('mobility',t(l,'Mobilität','Mobility'))]
    buttons=''.join(f'<button class="filter {"active" if key=="all" else ""}" data-filter="{key}" aria-pressed="{str(key=="all").lower()}">{label}</button>' for key,label in categories)
    releases=sorted([(r['release'],repo,p) for p in PROJECTS for repo in p['repos'] for r in [REPOS.get(repo,{})] if r.get('release')],key=lambda x:x[0].get('published_at') or '',reverse=True)[:6]
    rels=''.join(f'<a class="release" href="{esc(rel["html_url"])}"><span><strong>{esc(name(p,l))}</strong><small>{esc(repo)} · {date(rel.get("published_at"),l)}</small></span><span class="version">{esc(rel["tag_name"])} ↗</span></a>' for rel,repo,p in releases)
    unique={r for p in PROJECTS for r in p['repos']}
    stars=sum(REPOS.get(r,{}).get('stars',0) for r in unique)
    featured=''.join(card(p,l,root,True) for p in PROJECTS if p.get('featured'))
    catalog=''.join(card(p,l,root) for p in PROJECTS)
    media_projects = [p for p in PROJECTS if p.get('media')]
    media_projects.sort(key=lambda p: not any('youtube.com' in m.get('url','') for m in p['media']))
    press = ''.join(media(p,l,root) for p in media_projects)
    body=f'''<section class="hero"><div class="wrap hero-grid"><div><div class="eyebrow">{t(l,"Home Assistant · Open Source","Home Assistant · open source")}</div><h1>{title}.</h1><p>{t(l,"Lokale Lösungen für Wartung, Energie, Daten, Netzwerk und Gebäudetechnik. Entwickelt für den Alltag mit Home Assistant.","Local tools for maintenance, energy, data, networking and building automation. Built for everyday use with Home Assistant.")}</p><a class="btn btn-light" href="#projects">{t(l,"Projekte entdecken","Explore projects")} ↓</a></div><aside class="hero-side"><h2>{t(l,"Auf GitHub","On GitHub")}</h2><p>{t(l,"Öffentliche Repositories von bertel2020","Public repositories by bertel2020")}</p><div class="hero-metrics"><div><strong>{len(PROJECTS)}</strong><span>{t(l,"Projekte","Projects")}</span></div><div><strong>{stars}</strong><span>{t(l,"GitHub-Stars gesamt","Combined GitHub stars")}</span></div></div><p class="updated">{t(l,"GitHub-Datenstand","GitHub data as of")}: {date(SNAP["updated_at"],l)} · <a href="insights.html" style="color:#e2f5ee;text-decoration:underline">Project Insights →</a></p></aside></div></section>
<section class="section wrap"><div class="section-title"><h2>{t(l,"Im Fokus","Featured projects")}</h2></div><div class="featured">{featured}</div></section>
<section class="section wrap" id="projects"><div class="section-title"><h2>{t(l,"Alle Projekte","All projects")}</h2><div class="catalog-share" hidden><button type="button" class="btn btn-outline">{t(l,"Link kopieren","Copy link")}</button><span role="status"></span></div></div><div class="filters" aria-label="{t(l,"Projekte filtern","Filter projects")}"><input id="project-search" type="search" class="search" placeholder="{t(l,"Projekt oder Funktion suchen…","Search projects or features…")}" aria-label="{t(l,"Projekt oder Funktion suchen","Search projects or features")}">{buttons}</div>{compatibility_form(l)}<div class="catalog">{catalog}</div><p id="empty-state" class="empty" role="status" hidden>{t(l,"Keine passenden Projekte gefunden.","No matching projects.")}</p></section>
<section class="section wrap" id="releases"><div class="section-title"><h2>{t(l,"Aktuelle Releases","Latest releases")}</h2><p>{t(l,"Stabile Veröffentlichungen aus GitHub","Stable releases from GitHub")}</p></div><div class="release-list">{rels}</div><a class="back" href="news.html">{t(l,"Alle Meldungen und Releases","All news and releases")} →</a></section>
<section class="section wrap" id="media"><div class="section-title"><h2>{t(l,"Presse & Community","Press & Community")}</h2></div><div class="media-grid">{press}</div></section>'''
    return page(l,f'{title} | Roberto Martins',t(l,'Open-Source-Integrationen und Apps für Home Assistant von Roberto Martins.','Open-source integrations and apps for Home Assistant by Roberto Martins.'),folder(l)+'index.html',other,root,body)


def screenshot_demo(project, lang, root, demo):
    figures, links = [], []
    section = demo['id']
    for number, view in enumerate(demo['views'], 1):
        image_id = f"{project['id']}-{view['image']}-{lang}"
        path = f"images/{image_id}.png"
        target = f"{section}-{view['image']}"
        title = esc(view['title'])
        if section == 'repair':
            title = f"{t(lang, 'Schritt', 'Step')} {number} · {title}"
        thumb = f'thumbnails/{image_id}.jpg'
        image_bytes = (ROOT / 'assets' / path).read_bytes()
        width, height = struct.unpack('>II', image_bytes[16:24])
        path += '?v=' + hashlib.sha256(image_bytes).hexdigest()[:12]
        thumb_file = ROOT / 'assets' / thumb
        if thumb_file.is_file():
            thumb += '?v=' + hashlib.sha256(thumb_file.read_bytes()).hexdigest()[:12]
        else:
            thumb = path
        links.append(f"""<a href="#{target}">
<img src="{root}assets/{thumb}" alt="" loading="lazy">
<span>{title}</span></a>""")
        figures.append(f"""<figure class="panel" id="{target}">
<a class="screenshot-open" href="{root}assets/{path}" aria-label="{t(lang, 'Vergrößern', 'Enlarge')} · {title}">
<img src="{root}assets/{path}" alt="{title}" width="{width}" height="{height}" loading="lazy">
</a>
<figcaption>
<h3>{title}</h3>
<p>{esc(view['text'])}</p>
<div class="screenshot-actions">
<a class="screenshot-open" href="{root}assets/{path}">{t(lang, 'Vergrößern', 'Enlarge')} ⤢</a>
<a href="#{section}">{t(lang, 'Zur Übersicht', 'Back to overview')} ↑</a>
</div>
</figcaption>
</figure>""")
    return f"""<section class="wrap section screenshot-demo">
<h2 id="{section}">{esc(demo['title'])}</h2>
<nav class="screenshot-overview" aria-labelledby="{section}">{''.join(links)}</nav>
<div class="screenshot-grid">{''.join(figures)}</div>
</section>"""


def screenshot_viewer(lang):
    return f"""<dialog class="screenshot-viewer" aria-labelledby="viewer-title">
<div class="viewer-toolbar">
<h2 id="viewer-title"></h2>
<button type="button" class="btn btn-outline viewer-size">{t(lang, 'Anpassen', 'Fit to screen')}</button>
<button type="button" class="btn viewer-close" autofocus>{t(lang, 'Schließen', 'Close')}</button>
</div>
<div class="viewer-image" tabindex="0" role="region" aria-labelledby="viewer-title"><img alt=""></div>
</dialog>"""


def installation(project, lang):
    info = project['installation']
    kind = project['kind']
    bundle = kind == 'bundle'
    redirect = 'https://my.home-assistant.io/redirect/'
    def checked(source):
        stamp = source.get('checked_at')
        if not stamp:
            return ''
        label = t(lang, 'Geprüft am', 'Checked on')
        return f' <small>{label} {date(stamp, lang)}</small>'

    integration = REPOS.get(project['repos'][-1], {}).get('requirements', {})
    app = REPOS.get(project['repos'][0], {}).get('requirements', {})
    version, architectures = compatibility(project)
    requirements = []
    if version:
        minimum = t(lang, f'Home Assistant ab {version}', f'Home Assistant {version} or later')
        requirements.append(esc(minimum) + checked(integration))
    if bundle:
        requirements.append(t(lang, 'Die Dashboard-Karte benötigt die App ab 1.12.0, Dashboard-Elemente ab 1.30.0.',
                              'The dashboard card requires app version 1.12.0 or later, dashboard elements require 1.30.0 or later.'))
    if kind == 'app' and not version:
        requirements.append(t(lang, 'Die Anleitung nennt keine feste Mindestversion für Home Assistant OS.',
                              'The guide specifies no minimum Home Assistant OS version.'))
    hardware = esc(info[lang])
    if kind in ('app', 'bundle'):
        label = t(lang, 'Prozessorarchitekturen', 'Processor architectures')
        hardware += f'<div>{label}: {esc(", ".join(architectures))}{checked(app)}</div>'

    steps = []
    for repo in project['repos']:
        app = repo == project['repos'][0] and kind in ('app', 'bundle')
        branch = REPOS.get(repo, {}).get('branch', 'main')
        guide = f'{GH}/{repo}/blob/{branch}/'
        if bundle and app:
            guide += 'zeitarchiv/'
        default_lang = 'de' if repo in ('HA-audi_connect', 'HA-fritzbox_network', 'HA-fritzbox_phone', 'HA-Proxon_FWT', 'HA-kostal_piko', 'HA-bwt_aqa_perla') else 'en'
        guide += 'README.md' if lang == default_lang else f'README.{lang}.md'
        if app:
            title = t(lang, 'App installieren', 'Install the app')
            url = redirect + 'supervisor_add_addon_repository/?repository_url=' + quote(GH + '/' + repo, safe='')
            button = t(lang, 'App-Repository hinzufügen', 'Add app repository')
            text = t(lang, 'Füge das Repository hinzu. Installiere und starte die App im App-Store.',
                     'Add the repository, then install and start the app from the app store.')
            if bundle:
                text += t(lang, ' Kopiere in Zeitarchiv unter „Einstellungen → Verbindung“ den API-Token.',
                          ' In Zeitarchiv, copy the API token under Settings → Connection.')
            else:
                text += t(lang, ' Öffne Device Proxy in der Seitenleiste und richte eine Verbindung ein.',
                          ' Open Device Proxy in the sidebar and set up a connection.')
            setup = ''
        else:
            title = t(lang, 'Integration installieren', 'Install the integration')
            url = redirect + f'hacs_repository/?owner=bertel2020&repository={repo}&category=integration'
            button = 'HACS / Marketplace'
            text = t(lang, 'Lade die Integration herunter und starte Home Assistant neu. Füge danach die Integration unter „Geräte & Dienste“ hinzu.',
                     'Download the integration and restart Home Assistant. Then add the integration under Devices & services.')
            if bundle:
                text += t(lang, ' Gib den Host der App, den Port (Standard 8127) und den kopierten API-Token ein.',
                          ' Enter the app host, port (default 8127) and the API token you copied.')
            setup_url = redirect + 'config_flow_start/?domain=' + info['domain']
            setup = f'<a class="button-link" href="{esc(setup_url)}">{t(lang,"Integration hinzufügen","Add integration")} ↗</a>'
        prefix = f'{len(steps) + 1}. ' if bundle else ''
        steps.append(f"""<div class="install-step">
<h3>{prefix}{title}</h3>
<p>{esc(text)}</p>
<a class="btn" href="{esc(url)}">{button} ↗</a>
<div class="install-links">{setup}<a class="button-link" href="{esc(guide)}">{t(lang,"Anleitung","Guide")} ↗</a></div>
</div>""")

    return f"""<section class="wrap install-section">
<div class="panel">
<h2 id="installation">Installation</h2>
<dl class="install-requirements">
<div><dt>{t(lang,"Version","Version")}</dt><dd>{'<br>'.join(requirements)}</dd></div>
<div><dt>{t(lang,"Hardware und Zugang","Hardware and access")}</dt><dd>{hardware}</dd></div>
</dl>
<div class="install-steps">{''.join(steps)}</div>
</div></section>"""


def troubleshooting(project, lang, histories):
    # GitHub issue forms use the field IDs from each repository's bug template.
    forms = {
        'HA-Housekeeper': ('bug_report.yml', 'details', 'what'),
        'HA-Device-Proxy': ('bug_report.yml', 'version', 'what'),
        'HA-Enocean-Eltako': ('bug_report.yml', 'version', 'what'),
        'HA-fritzbox_network': ('bug_report.yml', 'details', 'what'),
        'HA-kostal_piko': ('bug.yml', 'versions', 'problem'),
        'HA-TPLink_Switch': ('bug_report.yml', 'details', 'what'),
        'HA-audi_connect': ('bug_report.md', '', 'body'),
    }
    sections = []
    for repo in project['repos']:
        component = 'app' if repo == 'HA-Apps' or project['kind'] == 'app' else 'integration'
        key = component if project['kind'] == 'bundle' else 'version'
        title = name(project, lang)
        if key != 'version':
            title += ' · ' + component.title()
        template, version_field, problem_field = forms.get(repo, ('', '', 'body'))
        url = f'{GH}/{repo}/issues/new'
        if template:
            url += '?template=' + template
        options, checks, fixes = [], [], []
        history = histories[repo]
        minimum, architectures = compatibility(project)
        requirement = t(lang, f'Home Assistant ab {minimum}', f'Home Assistant {minimum} or later') if minimum else ''
        if project['kind'] == 'bundle' and component == 'integration':
            requirement = t(lang, 'Für die Dashboard-Karte brauchst du die App ab 1.12.0, für Dashboard-Elemente ab 1.30.0.',
                            'The dashboard card requires app version 1.12.0 or later, dashboard elements require 1.30.0 or later.')
        if component == 'app':
            requirement = ('Home Assistant Supervisor' if project['kind'] == 'bundle' else 'Home Assistant OS')
            if architectures:
                requirement += ' · ' + ', '.join(architectures)
        target = 'update-check' if key == 'version' else 'update-check-' + key
        for index, symptom in enumerate(TROUBLESHOOTING[repo]):
            label, *steps = symptom[lang]
            options.append(f'<label><input type="radio" name="symptom-{key}" value="{index}"><span>{esc(label)}</span></label>')
            items = ''.join(f'<li>{esc(step)}</li>' for step in steps)
            checks.append(f'<ol hidden>{items}</ol>')
            if 'fix' not in symptom or not history:
                continue
            tag = symptom['fix']
            match = next(((i, entry) for i, entry in enumerate(history) if entry[0] == tag), None)
            if not match:
                continue
            fix_index, (_, summary, _, source) = match
            if 'cause' in symptom:
                summary = symptom['cause'][lang]
            requirements = ''
            if requirement:
                label = t(lang, 'Voraussetzungen für', 'Requirements for')
                requirements = f'<p>{label} {esc(history[0][0])} · {esc(requirement)}</p>'
            fixes.append(f"""<div class="confirmed-fix" data-symptom="{index}" data-fix-index="{fix_index}" hidden>
<h4>{t(lang, 'Fehlerbehebung ab', 'Fixed in')} {esc(tag)}</h4>
<p>{esc(summary)}</p>
<div class="fix-steps" hidden>
<h4>{t(lang, 'Manuelle Schritte bis', 'Manual steps through')} {esc(history[0][0])}</h4>
<ul></ul>
</div>
{requirements}
<div class="fix-links">
<a href="#{target}">{t(lang, 'Zum Update-Check', 'Open update check')}</a>
<a href="{esc(source)}">{t(lang, 'Versionshinweise', 'Release notes')} {esc(tag)} ↗</a>
</div></div>""")
        sections.append(f"""<div class="troubleshooting" data-version-key="{key}"
data-version-field="{version_field}" data-problem-field="{problem_field}">
<h3>{esc(title)}</h3>
<fieldset class="symptoms">
<legend>{t(lang, 'Symptom auswählen', 'Select a symptom')}</legend>
{''.join(options)}
<label><input type="radio" name="symptom-{key}" value="other"><span>{t(lang, 'Anderes Problem', 'Other issue')}</span></label>
</fieldset>
{''.join(checks)}
<ol hidden>
<li>{t(lang, 'Prüfe das Protokoll zum Zeitpunkt des Problems und notiere die erste Fehlermeldung.', 'Check the log at the time of the issue and note the first error message.')}</li>
<li>{t(lang, 'Notiere die Schritte, mit denen sich das Problem wiederholen lässt.', 'Note the steps that reproduce the issue.')}</li>
</ol>
{''.join(fixes)}
<div class="report" hidden>
<p>{t(lang, 'Problem bleibt bestehen?', 'Still having trouble?')} <span></span></p>
<a class="btn btn-outline" href="{esc(url)}">{t(lang, 'Problem auf GitHub melden', 'Report an issue on GitHub')} ↗</a>
<p class="note">{t(lang, 'Die Meldung ist öffentlich. Entferne persönliche Daten, Passwörter und Tokens vor dem Absenden.', 'Reports are public. Remove personal data, passwords and tokens before submitting.')}</p>
</div></div>""")
    return f"""<section class="wrap update-section">
<div class="panel">
<h2 id="troubleshooting">{t(lang, 'Hilfe bei Problemen', 'Troubleshooting')}</h2>
<div class="update-checks">{''.join(sections)}</div>
</div></section>"""


def update_check(project, lang, histories):
    checks = []
    for repo in project['repos']:
        history = histories[repo]
        component = 'App' if repo == 'HA-Apps' or project['kind'] == 'app' else 'Integration'
        heading = f'{name(project, lang)} · {component}' if project['kind'] == 'bundle' else name(project, lang)
        if not history:
            message = t(lang, 'Keine aktuelle Version verfügbar.', 'No current version available.')
            checks.append(f'<div><h3>{esc(heading)}</h3><p>{message}</p></div>')
            continue
        latest = history[0][0]
        key = component.lower() if project['kind'] == 'bundle' else 'version'
        anchor = f' id="update-check-{key}"' if key != 'version' else ''
        options = ''.join(f'<option value="{i}" data-version="{esc(entry[0])}">{esc(entry[0])}</option>'
                          for i, entry in enumerate(history))
        oldest = esc(history[-1][0])
        options += f'<option value="{len(history)}" data-version="before-{oldest}">{t(lang, "Älter als", "Earlier than")} {oldest}</option>'
        steps, releases = [], []
        for index, (tag, summary, update, url) in enumerate(history):
            if update:
                steps.append(f'<li data-index="{index}"><strong>{esc(tag)}</strong> {esc(update)}</li>')
            link = f'<a href="{esc(url)}">{esc(tag)} · {t(lang,"Versionshinweise","Release notes")} ↗</a>'
            releases.append(f'<li data-index="{index}">{link}<p>{esc(summary)}</p></li>' if summary
                            else f'<li data-index="{index}">{link}</li>')
        steps.reverse()
        checks.append(f"""<div class="update-check"{anchor}>
<h3>{esc(heading)}</h3>
<p>{t(lang, 'Aktuelle Version', 'Current version')} <strong>{esc(latest)}</strong></p>
<label>{t(lang, 'Installierte Version', 'Installed version')}
<select name="{key}" autocomplete="off">
<option value="">{t(lang, 'Version auswählen', 'Select a version')}</option>
{options}
</select></label>
<p class="update-status" role="status"></p>
<div class="update-results" hidden>
<div class="release-update" hidden>
<h4>{t(lang,'Manuelle Schritte und Hinweise','Manual steps and notes')}</h4>
<ul>{''.join(steps)}</ul>
</div>
<p class="update-coverage">{t(lang, 'Der Check zeigt die bekannten Hinweise. Prüfe auch die Originalhinweise aller aufgeführten Versionen.', 'This check shows known instructions. Review the original notes for each version listed below.')}</p>
<ol>{''.join(releases)}</ol>
</div></div>""")
    return f"""<section class="wrap update-section">
<div class="panel">
<div class="update-heading" id="update-check">
<h2>{t(lang, 'Update-Check', 'Update check')}</h2>
<button type="button" class="btn btn-outline" hidden>{t(lang, 'Link kopieren', 'Copy link')}</button>
<span role="status"></span>
</div>
<div class="update-checks">{''.join(checks)}</div>
</div></section>"""


def details(p,l):
    histories = {repo: news.update_history(repo, l, REPOS) for repo in p['repos']}
    root='../../' if l=='en' else '../'
    path=folder(l)+f"projects/{p['id']}.html"
    other=folder(t(l,'en','de'))+f"projects/{p['id']}.html"
    src=image(p,l)
    preview=f'<img class="preview" src="{root}assets/{src}" alt="{esc(name(p,l))} – {t(l,"Original-Screenshot","Original screenshot")}">' if src else ''
    repo=p['repos'][0]
    primary=GH+'/'+repo+('/tree/main/zeitarchiv' if p['id']=='zeitarchiv' else '')
    fts=''.join(f'<li>{esc(v)}</li>' for v in p[l]['features'])
    rows=''
    for r in p['repos']:
        data=REPOS.get(r,{})
        release=data.get('release',{})
        v=release.get('tag_name') or data.get('app_version','')
        stats=(f'<span>{data["stars"]} ★</span>' if 'stars' in data else '')+(f'<span>{esc(v)}</span>' if v else '')
        if release.get('asset_count'):
            stats+=f'<span>{release["downloads"]:,} {t(l,"Release-Downloads","release downloads")}</span>'
        link=f'<a href="{esc(release["html_url"])}">{t(l,"Release ansehen","View release")} ↗</a>' if release.get('html_url') else ''
        rows+=f'<div class="repo-row"><a href="{GH}/{r}">{r} ↗</a><div class="info"><a href="{GH}/{r}{'/tree/main/zeitarchiv' if r=='HA-Apps' else ''}#readme">README ↗</a>{stats}{link}</div></div>'
    med=media(p,l,root)
    demos = p[l].get('demo', [])
    links = [('installation', 'Installation'), ('update-check', t(l, 'Update-Check', 'Update check'))]
    links.append(('troubleshooting', t(l, 'Hilfe bei Problemen', 'Troubleshooting')))
    links.extend((demo['id'], demo['label']) for demo in demos)
    links.extend([
        ('features', t(l, 'Funktionen', 'Features')),
        ('github', 'GitHub'),
    ])
    if med:
        links.append(('media', t(l, 'Presse & Community', 'Press & Community')))
    jumps = ''.join(f'<a href="#{esc(target)}">{esc(label)}</a>' for target, label in links)
    demo_panel = ''.join(screenshot_demo(p, l, root, demo) for demo in demos)
    if demos:
        demo_panel += screenshot_viewer(l)
    body=f'''<section class="detail-top wrap"><div class="breadcrumbs"><a class="results-link" href="../index.html#projects">{t(l,"Zurück zu den Ergebnissen","Back to results")}</a> / {esc(name(p,l))}</div><div class="detail-grid {"" if src else "no-image"}"><div><div class="project-identity">{project_mark(p, root, detail=True)}<div class="kicker">{esc(kind(p,l))} · {esc(name(p,l))}</div></div><h1>{esc(p[l]['headline'])}</h1><p class="lead">{esc(p[l]['description'])}</p><div class="actions"><a class="btn" href="#installation">Installation ↓</a><a class="btn btn-outline" href="{esc(primary)}">GitHub ↗</a><a class="btn btn-outline" href="../news.html?project={esc(p['id'])}">{t(l,"Alle Änderungen","All changes")}</a></div></div>{preview}</div>
<nav class="project-nav" aria-label="{t(l,"Auf dieser Seite","On this page")}">{jumps}</nav></section>
{installation(p,l)}
{update_check(p,l,histories)}
{troubleshooting(p,l,histories)}
{demo_panel}
<section class="wrap detail-body"><article class="panel"><h2 id="features">{t(l,"Funktionen","Features")}</h2><ul>{fts}</ul></article><aside class="panel"><h2 id="github">GitHub</h2>{rows}<p class="note">{t(l,"Downloadzahlen zählen Release-Dateien, nicht eindeutige Installationen.","Download counts refer to release assets, not unique installations.")}</p><p><a class="button-link" href="{GH}/{repo}/issues">{t(l,"Feedback und Fehlermeldungen","Feedback and issues")} ↗</a></p></aside></section>
{('<section class="wrap section"><div class="section-title"><h2 id="media">'+t(l,"Presse & Community","Press & Community")+'</h2></div><div class="media-grid">'+med+'</div></section>') if med else ''}
<section class="wrap section"><div class="section-title"><h2>{t(l,"Weitere Projekte","More projects")}</h2></div><div class="catalog">{''.join(card(q,l,root).replace('href="projects/','href="') for q in PROJECTS if q!=p and q.get('featured'))}</div><a class="back results-link" href="../index.html#projects">← {t(l,"Zurück zu den Ergebnissen","Back to results")}</a></section>'''
    return path,page(l,f'{name(p,l)} | Roberto Martins',p[l]['description'],path,other,root,body,src)
if OUT.exists():shutil.rmtree(OUT)
OUT.mkdir()
shutil.copytree(ROOT/'static', OUT, dirs_exist_ok=True)
shutil.copytree(ROOT/'assets',OUT/'assets')
paths=[]
for l in ['de','en']:
    f=folder(l)+'index.html'
    dest=OUT/f;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(home(l),encoding='utf-8');paths.append(f)
    root="../" if l=="en" else ""
    title,description,body=news.render(dest.parent,BASE+'/'+folder(l),l,PROJECTS,REPOS)
    path=folder(l)+'news.html'
    other=folder(t(l,'en','de'))+'news.html'
    (OUT/path).write_text(page(l,title+' | Roberto Martins',description,path,other,root,body))
    paths.append(path)
    path=folder(l)+'insights.html'
    other=folder(t(l,'en','de'))+'insights.html'
    root='../' if l=='en' else ''
    desc=t(l,'GitHub-Stars, Release-Downloads und gemeldete Home-Assistant-Installationen.','GitHub stars, release downloads and reported Home Assistant installations.')
    (OUT/path).write_text(page(l,'Project Insights | Roberto Martins',desc,path,other,root,insights.content(l,root)),encoding='utf-8')
    paths.append(path)
    for p in PROJECTS:
        f,content=details(p,l);dest=OUT/f;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content,encoding='utf-8');paths.append(f)
insights.export(OUT)
(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{esc(url(f))}</loc></url>' for f in paths)+'</urlset>')
(OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'/sitemap.xml\n')
(OUT/'.nojekyll').touch()
print(f'Built {len(paths)} pages in {OUT}')
