"""Refresh a public project snapshot and download the author's approved screenshots."""
import concurrent.futures, datetime, json, os, pathlib, re, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/'data/projects.json').read_text())
DATA = ROOT/'data/snapshot.json'
OLD = json.loads(DATA.read_text()) if DATA.exists() else {'repos':{}}
TOKEN = os.getenv('GH_TOKEN','')
def request(url, api=False):
    headers = {'User-Agent':'bertel2020-project-site','Accept':'application/vnd.github+json' if api else 'image/*'}
    if api and TOKEN: headers['Authorization']='Bearer '+TOKEN
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=25) as r:
        return r.read()
def api(path):
    return json.loads(request('https://api.github.com'+path,True))
APP_CONFIGS = {
    'HA-Apps': 'zeitarchiv/config.yaml',
    'HA-Device-Proxy': 'device_proxy/config.yaml',
}
ARCHITECTURES = {'amd64', 'aarch64', 'armhf', 'armv7', 'i386'}
REQUIRED_VERSIONS = {p['repos'][-1] for p in CONFIG if p.get('installation', {}).get('minimum_ha')}


def installation_requirements(name, branch, previous):
    """Keep the last confirmed values and date together if the source fails."""
    path = APP_CONFIGS.get(name, 'hacs.json')
    url = f'https://raw.githubusercontent.com/bertel2020/{name}/{branch}/{path}'
    try:
        raw = request(url).decode('utf-8')
        if name in APP_CONFIGS:
            import yaml
            config = yaml.safe_load(raw)
            arch = config['arch']
            if not isinstance(arch, list) or not arch or not set(arch) <= ARCHITECTURES:
                raise ValueError('invalid architecture list')
            result = {'architectures': sorted(set(arch))}
        else:
            config = json.loads(raw)
            result = {}
        minimum = config.get('homeassistant')
        if minimum is not None:
            if not isinstance(minimum, str) or not re.fullmatch(r'[0-9]{4}\.(?:[1-9]|1[0-2])\.[0-9]+', minimum):
                raise ValueError('invalid Home Assistant version')
            result['minimum_ha'] = minimum
        elif 'minimum_ha' in previous or name in REQUIRED_VERSIONS:
            raise ValueError('missing Home Assistant version')
        if not result:
            return previous
        result['checked_at'] = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        return result
    except Exception as error:
        print(name, 'installation requirements retained:', error)
        return previous


def repo_data(name, metadata):
    info=metadata.get(name)
    previous = OLD['repos'].get(name, {})
    if not info:
        return name, previous
    result = {'stars':info['stargazers_count'],'forks':info['forks_count'],'url':info['html_url'],'branch':info['default_branch'],'pushed_at':info['pushed_at']}
    requirements = installation_requirements(name, result['branch'], previous.get('requirements', {}))
    if requirements:
        result['requirements'] = requirements
    try:
        release=api('/repos/bertel2020/'+name+'/releases/latest')
        result['release']={k:release[k] for k in ('tag_name','name','html_url','published_at')}
        result['release']['downloads']=sum(i.get('download_count',0) for i in release.get('assets',[]))
        result['release']['asset_count']=len(release.get('assets',[]))
    except urllib.error.HTTPError as e:
        if e.code!=404:
            print(name,'release refresh failed',e)
            if 'release' in OLD['repos'].get(name,{}): result['release']=OLD['repos'][name]['release']
    except Exception as e:
        print(name,'release refresh failed',e)
        if 'release' in OLD['repos'].get(name,{}): result['release']=OLD['repos'][name]['release']
    if name=='HA-Apps':
        try:
            url=f"https://raw.githubusercontent.com/bertel2020/{name}/{result['branch']}/zeitarchiv/config.yaml"
            match=re.search(r'^version:\s*[\x22\x27]?([^\s\x22\x27#]+)',request(url).decode(),re.M)
            if match: result['app_version']=match.group(1)
        except Exception as e:
            print('Zeitarchiv app version refresh failed:',e)
            if 'app_version' in OLD['repos'].get(name,{}): result['app_version']=OLD['repos'][name]['app_version']
    return name,result
def image(project,lang):
    src=project.get('images',{}).get(lang)
    if not src: return
    repo,path=src
    branch=metadata.get(repo,{}).get('default_branch','main')
    dest=ROOT/'assets'/'images'/f"{project['id']}-{lang}.png"
    try:
        data=request(f'https://raw.githubusercontent.com/bertel2020/{repo}/{branch}/{path}')
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data)>12_000_000: raise ValueError('invalid PNG or >12MB')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        print('Screenshot:',dest.name)
    except Exception as e: print('Screenshot retained if available:',dest.name,e)
if __name__ == '__main__':
    try:
        metadata={r['name']:r for r in api('/users/bertel2020/repos?per_page=100')}
    except Exception as e:
        if OLD.get('repos'):
            print('API unavailable, keeping previous snapshot:',e)
            raise SystemExit(0)
        raise
    names=sorted({n for p in CONFIG for n in p['repos']})
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        repos=dict(pool.map(lambda n:repo_data(n,metadata),names))
    DATA.write_text(json.dumps({'updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repos':repos},ensure_ascii=False,indent=2)+'\n')
    # Screenshots are optional and only come from the paths curated in projects.json.
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda pair:image(*pair),[(p,l) for p in CONFIG for l in ('de','en')]))
