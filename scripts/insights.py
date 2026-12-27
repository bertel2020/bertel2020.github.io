"""Generate public Insights content. Keep asset identifiers in the history branch only."""
import datetime, html, json, pathlib, csv, hashlib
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

def container_cell(repo, row, lang):
    packages = CONFIG['containers'].get(repo)
    if not packages:
        return '<td class="numeric">—</td>'
    links = []
    for arch, package in packages.items():
        url = f'https://github.com/{CONFIG["owner"]}/{repo}/pkgs/container/{package}'
        count = number(row.get('container_' + arch), lang)
        links.append(f'<a href="{e(url)}">{e(arch)} · {count} ↗</a>')
    total = number(row.get('container_downloads'), lang)
    return f'<td class="numeric container-count"><strong>{total}</strong>{"".join(links)}</td>'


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
<div class="insight-table-wrap" tabindex="0" aria-label="{title}">
<table class="insight-table container-summary"><thead><tr><th scope="col">App</th>
<th scope="col">{version_label}</th>{headings}</tr></thead><tbody>{''.join(rows)}</tbody></table>
</div>{container_charts(repos,names,lang)}</div></section>"""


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
    opts=''.join(f'<option value="{e(r)}">{e(n)}</option>' for r,n in names.items())
    rows=[]
    for r,n in sorted(names.items(),key=lambda x:-(value(repos.get(x[0],{}),'stars') or 0)):
        v=repos.get(r,{})
        mapping=CONFIG['analytics'].get(r,{})
        report=number(v.get('analytics_reports'),l)
        if mapping.get('shared_domain') and report!='—':report+='*'
        d7=change(days,r,'stars',7)
        d30=change(days,r,'stars',30)
        dl7=change(days,r,'asset_downloads',7)
        dl30=change(days,r,'asset_downloads',30)
        dl1=change(days,r,'asset_downloads',1)
        latest_downloads=number(v.get('latest_downloads'),l)
        cell=lambda x:f'<td class="numeric">{e(x)}</td>'
        rows.append(f'<tr><th scope="row"><a href="https://github.com/{CONFIG["owner"]}/{e(r)}">{e(n)} ↗</a><small>{e(r)} · {e(v.get("latest_version") or "—")}</small></th>'+cell(number(v.get('stars'),l))+cell(delta(d7,l))+cell(delta(d30,l))+container_cell(r,v,l)+cell(number(v.get('asset_downloads'),l))+cell(delta(dl1,l))+cell(delta(dl7,l))+cell(delta(dl30,l))+cell(latest_downloads)+cell(report)+'</tr>')
    def metric_card(label,v,note):
        return f'<div class="insight-kpi"><small>{e(label)}</small><strong>{e(v)}</strong><span>{e(note)}</span></div>'
    cards=''.join([
      metric_card(t(l,'GitHub-Stars','GitHub stars'),number(stars,l),f'{star_count}/{len(names)} '+t(l,'Repositories erfasst','repositories covered')),
      metric_card(t(l,'Release-Downloads','Release downloads'),number(downloads,l),f'{dc}/{len(names)} '+t(l,'Repositories mit Release-Dateien','repositories with release assets')),
      metric_card(t(l,'HA-Analysedaten','HA analytics'),f'{report_count}/{len(names)}',t(l,'Repositories mit gemeldeter Nutzung','repositories with reported usage')),
      metric_card(t(l,'Verlauf','History'),str(len(days)),t(l,'Tagesmessungen','daily observations'))])
    def za(repo):
        return number(value(repos.get(repo,{}),'analytics_reports'),l)
    zaapp,zaint=za('HA-Apps'),za('HA-Zeitarchiv')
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
            row['release_daily'] = release_growth(previous['repos'].get(repo), days[index]['repos'][repo])
    payload=json.dumps({'days':public_days,'labels':names,'lang':l,'youtube':CONFIG['youtube'],'containers':list(CONFIG['containers'])},ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return f'''<section class="wrap insight-top"><p class="breadcrumbs"><a href="index.html">{t(l,"Projekte","Projects")}</a> / Insights</p><div class="insight-heading"><div><h1>{title}</h1><p>{t(l,"Öffentliche GitHub- und Home-Assistant-Kennzahlen im Zeitverlauf.","Public GitHub and Home Assistant metrics over time.")}</p></div><div class="insight-date">{t(l,"Letzte Messung","Last observation")}<strong>{asof} UTC</strong><a href="{root}insights-history.csv" download>{t(l,"CSV exportieren","Export CSV")} ↓</a> · <a href="{root}insights-history.json" download>JSON ↓</a></div></div><div class="insight-kpis">{cards}</div></section>
<section class="wrap insight-section"><div class="insight-panel"><div class="insight-section-head"><div><h2>{t(l,"Entwicklung","Trends")}</h2><p>{t(l,"Wähle Repository, Kennzahl und Zeitraum.","Choose repository, metric and period.")}</p></div></div><div class="insight-controls">
<label>{t(l,"Repository","Repository")}<select id="insight-project"><option value="all">{t(l,"Alle (Stars & Downloads)","All (stars & downloads)")}</option>{opts}</select></label>
<label>{t(l,"Kennzahl","Metric")}<select id="insight-metric"><option value="stars">{t(l,"GitHub-Stars","GitHub stars")}</option><option value="container_downloads">{t(l,"Container-Downloads","Container downloads")}</option><option value="asset_downloads">{t(l,"Release-Downloads kumuliert","Cumulative release downloads")}</option><option value="release_daily">{t(l,"Release-Downloads pro Tag","Daily release downloads")}</option><option value="latest_downloads">{t(l,"Downloads neuestes Release","Latest release downloads")}</option><option value="analytics_reports">{t(l,"HA-Installationen (Opt-in)","HA installs (opt-in)")}</option><option value="youtube_views">YouTube ({t(l,"Aufrufe","views")})</option><option value="youtube_likes">YouTube Likes</option></select></label>
<label>{t(l,"Zeitraum","Period")}<select id="insight-period"><option value="7">7 {t(l,"Tage","days")}</option><option value="30" selected>30 {t(l,"Tage","days")}</option><option value="90">90 {t(l,"Tage","days")}</option><option value="all">{t(l,"Gesamt","All time")}</option></select></label></div>
<div class="insight-chart"><canvas id="insight-canvas" height="270" tabindex="0" role="img" aria-label="{t(l,"Verlauf der gewählten Kennzahl","History of the selected metric")}"></canvas><p class="insight-chart-note" id="insight-status" role="status">{t(l,"Es werden ausschließlich tatsächlich gemessene Werte dargestellt.","Only measured values are shown.")}</p></div>
<details class="insight-data"><summary>{t(l,"Messwerte als Tabelle","View values as table")}</summary><div id="insight-raw"></div></details></div></section>
<section class="wrap insight-section"><div class="insight-panel"><div class="insight-section-head"><div><h2>{t(l,"Zeitarchiv: App und Integration","Zeitarchiv: app and integration")}</h2><p>{t(l,"Gemeldete Installationen aus den offiziellen Home-Assistant-Analysedaten.","Reported installs from the official Home Assistant analytics datasets.")}</p></div></div><div class="insight-compare"><a href="{("projects/zeitarchiv.html")}"><small>Zeitarchiv {t(l,"App","app")}</small><strong>{zaapp}</strong><span>{t(l,"Add-on / App-Analytics","Add-on / app analytics")}</span></a><a href="projects/zeitarchiv.html"><small>Zeitarchiv {t(l,"Integration","integration")}</small><strong>{zaint}</strong><span>{t(l,"Custom-Integration-Analytics","Custom integration analytics")}</span></a></div><p class="note">{t(l,"Keine eindeutigen Nutzerzahlen. Eine Installation kann beide Komponenten melden; die Werte werden nicht addiert. Varianten mit anderer Repository-URL sind nicht enthalten.","Not unique users. One installation can report both components, so the values are not added. Variants with another repository URL are excluded.")}</p></div></section>
{container_summary(repos,names,l)}
<section class="wrap insight-section"><div class="insight-panel"><div class="insight-section-head"><div><h2>{t(l,"Repository-Ranking","Repository ranking")}</h2><p>{t(l,"Absteigend nach Stars. Scrollen für weitere Kennzahlen.","Sorted by stars. Scroll for additional metrics.")}</p></div></div><div class="insight-table-wrap" tabindex="0" aria-label="{t(l,"Repository-Ranking, horizontal scrollbar","Repository ranking, horizontally scrollable")}"><table class="insight-table"><thead><tr><th scope="col">{t(l,"Repository","Repository")}</th><th scope="col">Stars</th><th scope="col">★ 7d</th><th scope="col">★ 30d</th><th scope="col">{t(l,"Container-Downloads","Container downloads")}</th><th scope="col">{t(l,"Release-Downloads","Release downloads")}</th><th scope="col">DL 1d</th><th scope="col">DL 7d</th><th scope="col">DL 30d</th><th scope="col">{t(l,"Neuestes Release","Latest release")}</th><th scope="col">{t(l,"HA-Meldungen","HA reports")}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p class="note">{t(l,"— = nicht verfügbar oder noch keine Vergleichsmessung. * = Domain-Statistik kann andere Custom-Integrationen derselben Domain enthalten. Container-Downloads summieren die GitHub-Pakete für amd64 und aarch64 über alle Versionen. Die Summe setzt beide Werte voraus. Downloads zählen keine eindeutigen Installationen. DL = Nettodifferenz kumulierter Dateizähler bei vergleichbaren Beobachtungen.","— = unavailable or no comparable observation yet. * = domain statistics may include other custom integrations sharing that domain. Container downloads sum GitHub packages for amd64 and aarch64 across all versions. Both counts are required for the total. Downloads do not count unique installations. DL = net change of cumulative asset counters between comparable observations.")}</p></div></section>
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
