"""Public data only. Daily observations; never invent or backfill unavailable measurements."""
import concurrent.futures, datetime, json, os, pathlib, urllib.request, urllib.error, urllib.parse
import re
ROOT=pathlib.Path(__file__).resolve().parents[1]
CONF=json.loads((ROOT/'data/insights-config.json').read_text())
PROJECTS=json.loads((ROOT/'data/projects.json').read_text())
HISTORY=ROOT/'data/insights-history.json'
TOKEN=os.getenv('GH_TOKEN','')
OWNER=CONF['owner']
NOW=datetime.datetime.now(datetime.timezone.utc)
DAY=NOW.date().isoformat()
def get(url,github=False):
    headers={'User-Agent':'Mozilla/5.0 (compatible; bertel2020-ProjectInsights/1.0)','Accept':'application/json'}
    if github and TOKEN: headers['Authorization']='Bearer '+TOKEN
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=25) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if github and TOKEN and e.code in (401,403,404):
            headers.pop('Authorization',None)
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=25) as r:
                return json.load(r)
        raise
def api(path):
    return get('https://api.github.com'+path,True)
def analytics(source):
    try:
        data=get('https://analytics.home-assistant.io/'+source+'.json')
        if not isinstance(data,dict):raise ValueError('unexpected analytics data type')
        return data
    except Exception as e:
        print(f'{source}: unavailable ({type(e).__name__})')
        return None
def releases(repo):
    rows=[]
    for page in range(1,51):
        batch=api(f'/repos/{OWNER}/{repo}/releases?per_page=100&page={page}')
        if not isinstance(batch,list):raise ValueError('invalid releases payload')
        rows.extend(r for r in batch if not r.get('draft'))
        if len(batch)<100:return rows
    raise ValueError('release pagination limit exceeded; result incomplete')
def package_downloads(repo, package):
    """Read the exact total from the public package page, never the rounded label."""
    url = f'https://github.com/{OWNER}/{repo}/pkgs/container/{package}'
    request = urllib.request.Request(url, headers={
        'User-Agent': 'bertel2020-ProjectInsights/1.0',
        'Accept': 'text/html',
        'Accept-Language': 'en-US',
    })
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            page = response.read().decode('utf-8')
        totals = re.findall(r'Total downloads\s*</span>\s*<h3\b[^>]*\btitle="([0-9]+)"', page)
        if len(totals) != 1:
            raise ValueError('missing or ambiguous total')
        count = int(totals[0])
        print(f'GHCR {package}: {count}')
        return count
    except (OSError, ValueError) as error:
        print(f'GHCR {package}: unavailable ({type(error).__name__})')
        return None


def collect_containers(repos, previous):
    for repo, packages in CONF['containers'].items():
        if repo not in repos:
            continue
        counts = {arch: package_downloads(repo, name) for arch, name in packages.items()}
        earlier = previous.get('repos', {}).get(repo, {})
        if any(value is None for value in counts.values()) and earlier.get('container_downloads') is not None:
            # Keep the complete same-day observation instead of mixing two runs.
            counts = {arch: earlier.get('container_' + arch) for arch in packages}
        row = repos[repo]
        for arch, count in counts.items():
            row['container_' + arch] = count
        row['container_downloads'] = sum(counts.values()) if all(v is not None for v in counts.values()) else None


def collect_repo(repo,meta,analytics_datasets):
    stable=[]
    row={'stars':None,'forks':None,'release_count':None,'asset_downloads':None,'asset_ids':None,'latest_version':None,'latest_downloads':None,'analytics_reports':None}
    m=meta.get(repo)
    if m:
        row['stars']=m.get('stargazers_count')
        row['forks']=m.get('forks_count')
    else:
        print(repo,'metadata unavailable')
    try:
        records=releases(repo)
        row['release_count']=len(records)
        assets={str(a['id']):a['download_count'] for r in records for a in r.get('assets',[]) if 'id' in a and isinstance(a.get('download_count'),int)}
        # No release assets means "not measured" rather than 0 downloads (e.g. GHCR).
        if assets:
            row['asset_downloads']=sum(assets.values())
            row['asset_ids']=sorted(assets)
        stable=[r for r in records if not r.get('prerelease') and r.get('published_at')]
        if stable:
            latest=max(stable,key=lambda r:r['published_at'])
            row['latest_version']=latest.get('tag_name')
            latest_assets=latest.get('assets',[])
            if latest_assets:row['latest_downloads']=sum(a['download_count'] for a in latest_assets)
            row['release_url']=latest.get('html_url')
    except Exception as e:
        print(repo,'release data unavailable',type(e).__name__)
    mapping=CONF['analytics'].get(repo)
    if mapping:
        dataset=analytics_datasets.get(mapping['source'])
        entry=dataset.get(mapping['key']) if dataset is not None else None
        if isinstance(entry,dict) and isinstance(entry.get('total'),int):
            row['analytics_reports']=entry['total']
    print(repo, 'stars=',row['stars'],'release downloads=',row['asset_downloads'],'reports=',row['analytics_reports'])
    return repo,row,stable
def videos():
    key=os.getenv('YOUTUBE_API_KEY','')
    if not key:
        print('YouTube: YOUTUBE_API_KEY is missing, skipping statistics.')
        return {}
    query=urllib.parse.urlencode({'part':'statistics','id':','.join(v['id'] for v in CONF['youtube']),'key':key})
    try:
        result=get('https://www.googleapis.com/youtube/v3/videos?'+query)
        def number(s):return int(s) if (s is not None and str(s).isdigit()) else None
        stats = {v['id']:{'views':number(v.get('statistics',{}).get('viewCount')),'likes':number(v.get('statistics',{}).get('likeCount'))} for v in result.get('items',[])}
        views = sum(row['views'] is not None for row in stats.values())
        likes = sum(row['likes'] is not None for row in stats.values())
        print(f"YouTube: {views}/{len(CONF['youtube'])} view counts, {likes}/{len(CONF['youtube'])} like counts.")
        return stats
    except urllib.error.HTTPError as error:
        print(f'YouTube data unavailable: HTTP {error.code}')
        return {}
    except Exception as e:
        # Never log the exception URL: it contains the API key.
        print('YouTube data unavailable:',type(e).__name__)
        return {}
def main():
    old=json.loads(HISTORY.read_text()) if HISTORY.exists() else {'schema':1,'days':[]}
    if old.get('schema')!=1:raise ValueError('unknown history schema')
    if not isinstance(old.get('days'),list):raise ValueError('invalid history')
    try:
        meta={m['name']:m for m in api(f'/users/{OWNER}/repos?per_page=100')}
    except Exception as e:
        print('GitHub metadata unavailable:',type(e).__name__);meta={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        datasets=dict(zip(('custom_integrations','addons'),pool.map(analytics,('custom_integrations','addons'))))
    names=sorted({n for p in PROJECTS for n in p['repos']})
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results=list(pool.map(lambda n:collect_repo(n,meta,datasets),names))
    repos={repo:row for repo,row,_ in results}
    archive=ROOT/'data/releases.json'
    entries=json.loads(archive.read_text()) if archive.exists() else {}
    for repo,_,stable in results:
        for release in stable:
            entries[release['html_url']]={'repo':repo,'tag':release['tag_name'],'published':release['published_at']}
    archive.write_text(json.dumps(entries,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    yt=videos()
    # Multiple runs on one UTC day replace that day's sample. Keep valid values from
    # a previous same-day run if a source failed; never reuse yesterday as today's data.
    previous=next((d for d in old['days'] if d['date']==DAY),{})
    collect_containers(repos, previous)
    for repo,row in repos.items():
        earlier=previous.get('repos',{}).get(repo,{})
        for k,v in earlier.items():
            if k.startswith('container_'):
                continue
            if k in ('stars','forks','analytics_reports') or row['release_count'] is None:
                if row.get(k) is None and v is not None:row[k]=v
    for vid,row in previous.get('youtube',{}).items():
        if vid not in yt:yt[vid]=row
        else:
            for k,v in row.items():
                if yt[vid].get(k) is None:yt[vid][k]=v
    day={'date':DAY,'captured_at':NOW.isoformat(),'repos':repos,'youtube':yt}
    days=[d for d in old['days'] if d['date']!=DAY]+[day]
    # Store every recorded observation (including gaps/nulls); no fabricated rows.
    old['days']=sorted(days,key=lambda d:d['date'])
    HISTORY.write_text(json.dumps(old,ensure_ascii=False,separators=(',',':'))+'\n')
    print(f'History: {len(old["days"])} daily observations')
if __name__=='__main__':main()
