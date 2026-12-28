"""Generate public Insights content. Keep asset identifiers in the history branch only."""
import datetime, html, json, pathlib, csv, hashlib
from urllib.parse import urlencode
ROOT=pathlib.Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'data/insights-config.json').read_text())
PROJECTS=json.loads((ROOT/'data/projects.json').read_text())
def e(s):return html.escape(str(s),quote=True)
def t(l,de,en):return de if l=='de' else en
def number(x,l):return '—' if x is None else f'{x:,}'.replace(',',t(l,'.',','))
def delta(x,l):return '—' if x is None else ('+' if x>0 else '')+number(x,l)
def date(s,l):
    return datetime.date.fromisoformat(s[:10]).strftime(t(l,'%d.%m.%Y','%Y-%m-%d'))
def load():
    f=ROOT/'data/insights-history.json'
    data=json.loads(f.read_text()) if f.exists() else {'schema':1,'days':[]}
    return sorted(data['days'],key=lambda x:x['date'])
def labels(l):
    return {r:CONFIG['analytics'].get(r,{}).get('label_'+l,p.get('name_en',p['name']) if l=='en' else p['name']) for p in PROJECTS for r in p['repos']}
def value(row,metric):return row.get(metric) if isinstance(row,dict) else None
def previous(days,days_ago):
    date1=datetime.date.fromisoformat(days[-1]['date'])-datetime.timedelta(days=days_ago)
    return next((d for d in days if d['date']==date1.isoformat()),None)
def change(days,repo,metric,span):
    if not days:return None
    old=previous(days,span)
    if old is None:return None
    now=days[-1]['repos'].get(repo,{})
    past=old['repos'].get(repo,{})
    a,b=value(now,metric),value(past,metric)
    if a is None or b is None:return None
    if metric=='asset_downloads':
        return release_growth(past, now)
    return a-b
def totals(latest,metric,names):
    actual=[value(latest.get('repos',{}).get(n,{}),metric) for n in names]
    good=[x for x in actual if x is not None]
    return (sum(good) if good else None,len(good))
def thumbnail(root, video_id):
    return f'<img class="video-preview" src="{root}assets/videos/{e(video_id)}.jpg" width="1280" height="720" alt="" loading="lazy">'

def release_growth(previous, current):
    if not previous or not current:
        return None
    old_ids, new_ids = previous.get('asset_ids'), current.get('asset_ids')
    before, after = previous.get('asset_downloads'), current.get('asset_downloads')
    if not old_ids or not new_ids or before is None or after is None:
        return None
    if not set(old_ids).issubset(new_ids) or after < before:
        return None
    return after - before


def container_charts(repos, names, lang):
    series = {repo: repos.get(repo, {}).get('container_daily', {}) for repo in CONFIG['containers']}
    dates = sorted({day for values in series.values() for day in values})
    if not dates:
        return ''

    charts = []
    for repo, values in series.items():
        peak = max((value for value in values.values() if value is not None), default=0)
        bars = []
        for day in dates:
            count = values.get(day)
            value = t(lang,'Keine Messung','No measurement') if count is None else f'{number(count,lang)} Downloads'
            label = f'{date(day, lang)} · {value}'
            height = 100 * count / peak if count and peak else 0
            state = 'missing' if count is None else 'zero' if count == 0 else ''
            bars.append(f'<button type="button" class="daily-bar {state}" aria-label="{label}"><i style="height:{height:.3f}%"></i></button>')
        charts.append(f"""<div class="daily-chart">
<h3>{e(names[repo])}</h3>
<div class="daily-plot">
<div class="daily-scale"><span>{number(peak,lang)}</span><span>0</span></div>
<div class="daily-bars" role="group" aria-label="{e(names[repo])}">{''.join(bars)}</div></div>
<div class="daily-dates"><span>{date(dates[0],lang)}</span><span>{date(dates[-1],lang)}</span></div>
</div>""")

    headings = ''.join(f'<th scope="col">{e(names[repo])}</th>' for repo in series)
    rows = []
    for day in reversed(dates):
        cells = ''.join(f'<td>{number(values.get(day),lang)}</td>' for values in series.values())
        rows.append(f'<tr><th scope="row">{date(day,lang)}</th>{cells}</tr>')
    title = t(lang,'Downloads pro Tag','Downloads per day')
    note = t(lang,'Die Skala jeder App reicht von 0 bis zu ihrem höchsten Tageswert. Grau markiert fehlende Daten.',
             'Each app has its own scale from zero to its highest daily count. Grey marks missing data.')
    return f"""<div class="daily-downloads">
<h3>{title}</h3><p>{note}</p>
<div class="daily-charts">{''.join(charts)}</div>
<details class="insight-data"><summary>{t(lang,'Alle Tageswerte anzeigen','Show all daily values')}</summary>
<table><thead><tr><th scope="col">{t(lang,'Datum (UTC)','Date (UTC)')}</th>{headings}</tr></thead>
<tbody>{''.join(rows)}</tbody></table></details></div>"""


def container_summary(repos, names, lang):
    title = t(lang, 'Container-Downloads', 'Container downloads')
    version_label = t(lang, 'Aktuelle Version', 'Current version')
    note = t(lang, 'Zuwachs über alle Versionen für amd64 und aarch64. Die Zeiträume schließen den laufenden UTC-Tag ein. Die Versionszahl gilt für das gemeinsame „latest“-Tag.',
             'Growth across all versions for amd64 and aarch64. Each period includes the current UTC day. Version downloads refer to the shared “latest” tag.')
    rows = []
    for repo in CONFIG['containers']:
        row = repos.get(repo, {})
        version = row.get('container_version') or '—'
        count = number(row.get('container_version_downloads'), lang)
        changes = ''.join(f'<td>{delta(row.get(f"container_{n}d"),lang)}</td>' for n in (1,7,30))
        rows.append(f'<tr><th scope="row">{e(names[repo])}</th><td>{count}<small>{e(version)}</small></td>{changes}</tr>')
    headings = ''.join(f'<th scope="col">{n} {t(lang,"Tag" if n==1 else "Tage","day" if n==1 else "days")}</th>' for n in (1,7,30))
    return f"""<section class="wrap insight-section"><div class="insight-panel">
<div class="insight-section-head"><div><h2>{title}</h2><p>{note}</p></div></div>
{container_charts(repos,names,lang)}
<div class="insight-table-wrap" tabindex="0" aria-label="{title}">
<table class="insight-table container-summary"><thead><tr><th scope="col">App</th>
<th scope="col">{version_label}</th>{headings}</tr></thead><tbody>{''.join(rows)}</tbody></table>
</div></div></section>"""


def trend_link(repo, column, label, lang, display):
    metrics = {
        'stars': 'stars',
        'containers': 'container_downloads',
        'downloads': 'asset_downloads',
        'latest': 'latest_downloads',
        'reports': 'analytics_reports',
    }
    if '_change_' in column:
        kind, period = column.split('_change_')
        metric = 'star_daily' if kind == 'star' else 'release_daily'
    else:
        metric, period = metrics[column], '30'
    query = urlencode({'repo': repo, 'metric': metric, 'period': period})
    caption = t(lang, 'Verlauf anzeigen', 'View trend')
    accessible = f'{caption} · {repo} · {label}'
    return f'<a class="trend-link" href="?{e(query)}#insight-trend" aria-label="{e(accessible)} · {display}">{display} <span aria-hidden="true">↗</span></a>'


def daily_changes(days, names, lang):
    if not days:
        return ''
    today = date(days[-1]['date'], lang)
    yesterday = previous(days, 1)
    title = t(lang, 'Seit gestern', 'Since yesterday')
    if not yesterday:
        note = t(lang, 'Für den Tagesvergleich fehlt die Messung vom Vortag.',
                 'The previous day’s observation is missing.')
        return f'<section class="wrap insight-section"><div class="insight-panel"><h2>{title}</h2><p>{note}</p></div></section>'
    interval = date(yesterday['date'], lang) + ' – ' + today
    cards = []
    for metric, label in [('stars', t(lang, 'GitHub-Stars', 'GitHub stars')),
                          ('asset_downloads', t(lang, 'Release-Downloads', 'Release downloads'))]:
        changes = {repo: change(days, repo, metric, 1) for repo in names}
        measured = {repo: value for repo, value in changes.items() if value is not None}
        total = sum(measured.values()) if measured else None
        coverage = t(lang, f'{len(measured)} von {len(names)} vergleichbar', f'{len(measured)} of {len(names)} comparable')
        movers = sorted((repo for repo in measured if measured[repo]), key=lambda repo: -abs(measured[repo]))
        items = ''.join(f'<li>{e(names[repo])} <strong>{delta(measured[repo], lang)}</strong></li>' for repo in movers)
        if not items and measured:
            items = f'<li>{t(lang, "Keine Änderungen", "No changes")}</li>'
        cards.append(f"""<div class="daily-change"><h3>{label}</h3>
<strong>{delta(total,lang)}</strong><small>{coverage}</small><ul>{items}</ul></div>""")
    return f"""<section class="wrap insight-section"><div class="insight-panel">
<div class="insight-section-head"><div><h2>{title}</h2><p>{interval} · UTC</p></div></div>
<div class="daily-changes">{''.join(cards)}</div></div></section>"""


def repository_ranking(days, names, repos, lang):
    metrics = {
        'stars': t(lang, 'GitHub-Stars', 'GitHub stars'),
        'star_change': t(lang, 'Veränderung der Stars', 'Change in stars'),
        'downloads': t(lang, 'Release-Downloads', 'Release downloads'),
        'download_change': t(lang, 'Neue Release-Downloads', 'New release downloads'),
        'reports': t(lang, 'Gemeldete Installationen', 'Reported installs'),
        'containers': t(lang, 'Container-Downloads', 'Container downloads'),
        'latest': t(lang, 'Downloads des neuesten Releases', 'Latest release downloads'),
    }
    periods = (1, 7, 30)
    labels = {}
    for key, label in metrics.items():
        if key.endswith('_change'):
            for period in periods:
                duration = t(lang, '1 Tag', '1 day') if period == 1 else t(lang, f'{period} Tage', f'{period} days')
                labels[f'{key}_{period}'] = f'{label} · {duration}'
        else:
            labels[key] = label
    ranking = []
    for repo, name in names.items():
        row = repos.get(repo, {})
        values = {
            'stars': row.get('stars'), 'downloads': row.get('asset_downloads'),
            'reports': row.get('analytics_reports'), 'latest': row.get('latest_downloads'),
            'containers': row.get('container_downloads'),
        }
        for period in periods:
            values[f'star_change_{period}'] = change(days, repo, 'stars', period)
            values[f'download_change_{period}'] = change(days, repo, 'asset_downloads', period)
        ranking.append((repo, name, row, values))

    default, span = 'stars', 1
    for period in periods:
        candidates = ('download_change', 'star_change')
        available = next((key for key in candidates if any(
            entry[3][f'{key}_{period}'] is not None for entry in ranking)), None)
        if available:
            default, span = available, period
            break
    selected = default if default == 'stars' else f'{default}_{span}'
    ranking.sort(key=lambda r: (r[3][selected] is None, -(r[3][selected] or 0)))
    options = ''.join(f'<option value="{key}" {"selected" if key == default else ""}>{e(label)}</option>'
                      for key, label in metrics.items())
    period_options = ''.join(f'<option value="{n}" {"selected" if n == span else ""}>{t(lang, "1 Tag", "1 day") if n == 1 else t(lang, f"{n} Tage", f"{n} days")}</option>'
                             for n in periods)
    entries = []
    for repo, name, row, values in ranking:
        url = f'https://github.com/{CONFIG["owner"]}/{e(repo)}'
        version = e(row.get('latest_version') or row.get('container_version') or '—')
        items = []
        for key, label in labels.items():
            value = values[key]
            if value is None:
                continue
            display = delta(value, lang) if '_change_' in key else number(value, lang)
            link = trend_link(repo, key, label, lang, display)
            if key == 'reports' and CONFIG['analytics'].get(repo, {}).get('shared_domain'):
                link += f'<small>{t(lang, "Geteilte Domain", "Shared domain")}</small>'
            if key == 'containers':
                packages = CONFIG['containers'].get(repo, {})
                for arch, package in packages.items():
                    count = number(row.get('container_' + arch), lang)
                    link += f'<small><a href="{url}/pkgs/container/{e(package)}">{e(arch)} · {count} ↗</a></small>'
            items.append(f'<div data-column="{key}" data-value="{value}" data-display="{display}"><dt>{e(label)}</dt><dd>{link}</dd></div>')
        summary = delta(values[selected], lang) if '_change_' in selected else number(values[selected], lang)
        entries.append(f"""<details data-repo="{e(repo)}">
<summary><span>{e(name)}</span><canvas width="112" height="28" aria-hidden="true"></canvas><strong>{summary}</strong></summary>
<div class="ranking-details"><a href="{url}">{e(repo)} ↗</a><small>{version}</small>
<dl>{''.join(items)}</dl></div></details>""")
    title = t(lang, 'Repository-Ranking', 'Repository ranking')
    return f"""<section class="wrap insight-section"><div class="insight-panel" id="repository-ranking">
<div class="insight-section-head"><div><h2>{title}</h2>
<p>{t(lang, 'Die Linien zeigen den Gesamtstand der letzten 30 Tage. — steht für fehlende Werte. Öffne ein Repository und wähle eine Zahl für den Verlauf.', 'Lines show totals over the last 30 days. — indicates missing values. Expand a repository and select a number for its trend.')}</p></div></div>
<div class="insight-controls" hidden>
<label>{t(lang, 'Sortieren nach', 'Sort by')}<select id="ranking-metric">{options}</select></label>
<label>{t(lang, 'Zeitraum', 'Period')}<select id="ranking-period">{period_options}</select></label>
</div>
<div class="ranking-list">{''.join(entries)}</div>
</div></section>"""


def installation_reports(repos, names, lang):
    counts = {repo: value(repos.get(repo, {}), 'analytics_reports') for repo in names}
    peak = max((count for count in counts.values() if count is not None), default=0)
    ordered = sorted(names, key=lambda repo: (counts[repo] is None, -(counts[repo] or 0)))
    rows = []
    title = t(lang, 'Gemeldete Installationen', 'Reported installs')
    for repo in ordered:
        count = counts[repo]
        mapping = CONFIG['analytics'].get(repo, {})
        kind = 'App' if mapping.get('source') == 'addons' else 'Integration'
        if mapping.get('shared_domain'):
            kind += ' · ' + t(lang, 'Geteilte Domain', 'Shared domain')
        if count is None:
            result = f'<span>{t(lang, "Keine Daten", "No data")}</span>'
        else:
            width = count / peak * 100 if peak else 0
            link = trend_link(repo, 'reports', title, lang, number(count, lang))
            result = f'<div class="report-bar" aria-hidden="true"><i style="width:{width:.3f}%"></i></div>{link}'
        rows.append(f'<li><div>{e(names[repo])}<small>{kind}</small></div>{result}</li>')
    note = t(lang, 'Home Assistant Analytics erfasst freiwillige Meldungen. Bei geteilten Domains können weitere Integrationen enthalten sein. Eine Installation kann mehrere Komponenten melden.',
             'Home Assistant Analytics collects voluntary reports. Shared domains may include other integrations. One installation can report multiple components.')
    return f"""<section class="wrap insight-section"><div class="insight-panel" id="installation-reports">
<h2>{title}</h2><p>{note}</p>
<ul>{''.join(rows)}</ul></div></section>"""


def content(l,root):
    script_version = hashlib.sha256((ROOT/'assets/insights.js').read_bytes()).hexdigest()[:12]
    days=load()
    last=days[-1] if days else {'date':'','repos':{},'youtube':{}}
    names=labels(l)
    repos=last['repos']
    stars,star_count=totals(last,'stars',names)
    downloads,dc=totals(last,'asset_downloads',names)
    report_count=sum(1 for n in names if value(repos.get(n,{}),'analytics_reports') is not None)
    title=t(l,'Project Insights','Project Insights')
    asof=date(last['date'],l) if days else '—'
    if last.get('captured_at'):
        captured = datetime.datetime.fromisoformat(last['captured_at'].replace('Z', '+00:00'))
        asof += captured.astimezone(datetime.timezone.utc).strftime(' %H:%M')
    opts=''.join(f'<option value="{e(r)}">{e(n)}</option>' for r,n in names.items())
    def metric_card(label,v,note):
        return f'<div class="insight-kpi"><small>{e(label)}</small><strong>{e(v)}</strong><span>{e(note)}</span></div>'
    cards=''.join([
      metric_card(t(l,'GitHub-Stars','GitHub stars'),number(stars,l),f'{star_count}/{len(names)} '+t(l,'Repositories erfasst','repositories covered')),
      metric_card(t(l,'Release-Downloads','Release downloads'),number(downloads,l),f'{dc}/{len(names)} '+t(l,'Repositories mit Release-Dateien','repositories with release assets')),
      metric_card(t(l,'Repositories mit gemeldeten Installationen','Repositories with reported installs'),t(l,f'{report_count} von {len(names)}',f'{report_count} of {len(names)}'),t(l,'Home Assistant Analytics','Home Assistant Analytics')),
      metric_card(t(l,'Verlauf','History'),str(len(days)),t(l,'Tagesmessung','daily observation') if len(days)==1 else t(l,'Tagesmessungen','daily observations'))])
    video_rows=''
    for v in CONFIG['youtube']:
        stats=last.get('youtube',{}).get(v['id'],{})
        video_rows+=f'<a class="insight-video" href="https://www.youtube.com/watch?v={e(v["id"])}">{thumbnail(root, v["id"])}<strong>{e(v["name"])}</strong><span>{number(stats.get("views"),l)} {t(l,"Aufrufe","views")} · {number(stats.get("likes"),l)} Likes ↗</span></a>'
    # Embed only public displayed data. No asset IDs and no key.
    public_days=[{'date':d['date'],'repos':{r:{k:v.get(k) for k in ('stars','forks','asset_downloads','container_downloads','latest_downloads','analytics_reports')} for r,v in d['repos'].items()},'youtube':d.get('youtube',{})} for d in days]
    for index, day in enumerate(public_days):
        previous = days[index-1] if index else None
        if not previous or (datetime.date.fromisoformat(day['date']) - datetime.date.fromisoformat(previous['date'])).days != 1:
            continue
        for repo, row in day['repos'].items():
            prior = previous['repos'].get(repo, {})
            row['release_daily'] = release_growth(prior, days[index]['repos'][repo])
            before, after = value(prior, 'stars'), row.get('stars')
            if before is not None and after is not None:
                row['star_daily'] = after - before
    payload=json.dumps({'days':public_days,'labels':names,'lang':l,'youtube':CONFIG['youtube'],'containers':list(CONFIG['containers'])},ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return f'''<section class="wrap insight-top"><p class="breadcrumbs"><a href="index.html">{t(l,"Projekte","Projects")}</a> / Insights</p><div class="insight-heading"><div><h1>{title}</h1><p>{t(l,"Öffentliche GitHub- und Home-Assistant-Kennzahlen im Zeitverlauf.","Public GitHub and Home Assistant metrics over time.")}</p></div><div class="insight-date">{t(l,"Letzte Messung","Last observation")}<strong>{asof} UTC</strong><a href="{root}insights-history.csv" download>{t(l,"CSV exportieren","Export CSV")} ↓</a> · <a href="{root}insights-history.json" download>JSON ↓</a></div></div><div class="insight-kpis">{cards}</div></section>
{daily_changes(days, names, l)}
{container_summary(repos,names,l)}
{repository_ranking(days, names, repos, l)}
<section class="wrap insight-section"><div class="insight-panel"><div class="insight-section-head"><div><h2 id="insight-trend" tabindex="-1">{t(l,"Entwicklung","Trends")}</h2><p>{t(l,"Wähle Repository, Kennzahl und Zeitraum.","Choose repository, metric and period.")}</p></div></div><div class="insight-controls">
<label>{t(l,"Repository","Repository")}<select id="insight-project"><option value="all">{t(l,"Alle (Stars & Downloads)","All (stars & downloads)")}</option>{opts}</select></label>
<label>{t(l,"Kennzahl","Metric")}<select id="insight-metric"><option value="stars">{t(l,"GitHub-Stars","GitHub stars")}</option><option value="star_daily">{t(l,"Veränderung der Stars pro Tag","Daily change in stars")}</option><option value="container_downloads">{t(l,"Container-Downloads","Container downloads")}</option><option value="asset_downloads">{t(l,"Release-Downloads kumuliert","Cumulative release downloads")}</option><option value="release_daily">{t(l,"Release-Downloads pro Tag","Daily release downloads")}</option><option value="latest_downloads">{t(l,"Downloads neuestes Release","Latest release downloads")}</option><option value="analytics_reports">{t(l,"HA-Installationen (Opt-in)","HA installs (opt-in)")}</option><option value="youtube_views">YouTube ({t(l,"Aufrufe","views")})</option><option value="youtube_likes">YouTube Likes</option></select></label>
<label>{t(l,"Zeitraum","Period")}<select id="insight-period"><option value="1">{t(l,"1 Tag","1 day")}</option><option value="7">7 {t(l,"Tage","days")}</option><option value="30" selected>30 {t(l,"Tage","days")}</option><option value="90">90 {t(l,"Tage","days")}</option><option value="all">{t(l,"Gesamt","All time")}</option></select></label></div>
<div class="insight-chart"><div class="trend-compact" hidden></div><canvas id="insight-canvas" height="270" tabindex="0" role="img" aria-label="{t(l,"Verlauf der gewählten Kennzahl","History of the selected metric")}"></canvas><p class="insight-chart-note" id="insight-status" role="status">{t(l,"Es werden ausschließlich tatsächlich gemessene Werte dargestellt.","Only measured values are shown.")}</p></div>
<details class="insight-data"><summary>{t(l,"Messwerte als Tabelle","View values as table")}</summary><div id="insight-raw"></div></details></div></section>
{installation_reports(repos, names, l)}
<section class="wrap insight-section"><div class="insight-panel"><h2>YouTube · Zeitarchiv</h2><p>{t(l,"Automatische Aufrufe und Likes über die optionale YouTube Data API. Ohne konfigurierten Schlüssel bleiben die Werte offen.","Automatic views and likes via the optional YouTube Data API. Without a configured key, values remain unavailable.")}</p><div class="insight-videos">{video_rows}</div></div></section>
<section class="wrap insight-section"><div class="insight-panel"><h2>{t(l,"Datenquellen & Methodik","Sources & methodology")}</h2><ul><li><a href="https://docs.github.com/en/rest/releases/releases">GitHub REST API ↗</a>: {t(l,"alle öffentlichen Releases inklusive Pre-Releases, Downloadzähler der vorhandenen Dateien. Eine entfernte Datei kann den Gesamtzähler senken; in diesem Fall wird keine irreführende Differenz berechnet.","all public releases including pre-releases, download counts of existing assets. Removed assets may lower totals; in that case, no misleading delta is calculated.")}</li><li><a href="https://analytics.home-assistant.io/">Home Assistant Analytics ↗</a>: {t(l,"freiwillig gemeldete Installationen nach Integrations-Domain bzw. App-ID. Keine vollständige Nutzerzählung.","opt-in installations by integration domain or app ID. Not a complete user count.")}</li><li><a href="https://developers.google.com/youtube/v3/docs/videos/list">YouTube Data API ↗</a>: {t(l,"optionale Daten für veröffentlichte Videos, nur bei konfiguriertem Schlüssel.","optional data for published videos, only with a configured API key.")}</li></ul><p>{t(l,"Ein Snapshot pro UTC-Kalendertag, am selben Tag aktualisierbar. Fehlende Werte werden nicht geschätzt. Vergleiche nach 1, 7 oder 30 Tagen benötigen eine Messung am jeweiligen Vergleichstag.","One snapshot per UTC calendar day, replaceable on the same day. Missing values are not estimated. 1-, 7- and 30-day comparisons require a measurement on the respective comparison date.")}</p><a class="button-link" href="{root}insights-history.json">{t(l,"Öffentliche Rohdaten als JSON","Public raw data as JSON")} ↗</a></div></section>
<script id="insights-data" type="application/json">{payload}</script><script defer src="{root}assets/insights.js?v={script_version}"></script>'''
def export(out):
    days=load()
    rows=[]
    for d in days:
        for repo,v in d['repos'].items():
            rows.append({'date':d['date'],'repository':repo,**{k:v.get(k) for k in ('stars','forks','release_count','asset_downloads','container_downloads','container_amd64','container_aarch64','container_version','container_version_downloads','container_1d','container_7d','container_30d','latest_version','latest_downloads','analytics_reports')}})
    with (out/'insights-history.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,lineterminator='\n',fieldnames=['date','repository','stars','forks','release_count','asset_downloads','container_downloads','container_amd64','container_aarch64','container_version','container_version_downloads','container_1d','container_7d','container_30d','latest_version','latest_downloads','analytics_reports'])
        writer.writeheader();writer.writerows(rows)
    clean=[{**d,'repos':{r:{k:v for k,v in m.items() if k!='asset_ids'} for r,m in d['repos'].items()}} for d in days]
    (out/'insights-history.json').write_text(json.dumps({'schema':1,'days':clean},ensure_ascii=False,indent=2)+'\n')
