import json
import io
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
sys.path.insert(0, str(ROOT/'scripts'))
import collect_insights as collector
import insights
import news
import release_summaries
import refresh


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.targets = []
        self.ids = set()
        self.canonical = None
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if attrs.get('rel') == 'canonical':
            self.canonical = attrs['href']
        for attr in ('src', 'href'):
            if attr in attrs and not urlsplit(attrs[attr]).scheme:
                self.targets.append(urlsplit(attrs[attr]))


class Website(unittest.TestCase):
    def test_demo_sources_cover_all_views(self):
        expected = {
            f"{project['id']}-{view['image']}-{lang}"
            for project in refresh.CONFIG for lang in ('de', 'en')
            for demo in project[lang].get('demo', []) for view in demo['views']
        }
        sources = list(refresh.demo_sources())
        self.assertEqual({key for key, _, _ in sources}, expected)
        self.assertEqual(len(sources), len(expected))

    def test_demo_refresh_preserves_last_good_pair(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp, patch.object(refresh, 'ROOT', Path(tmp)):
            assets = Path(tmp) / 'assets'
            assets.mkdir()
            png = assets / 'images/demo.png'
            jpg = assets / 'thumbnails/demo.jpg'
            job = ('demo', 'HA-Apps', 'demo.png', 'main')
            stream = io.BytesIO()
            Image.new('RGB', (800, 400), 'blue').save(stream, 'PNG')
            data = stream.getvalue()
            with patch.object(refresh, 'request', return_value=data):
                refresh.refresh_demo(*job)
                self.assertEqual(png.read_bytes(), data)
                with Image.open(jpg) as preview:
                    self.assertEqual(preview.size, (384, 192))
                with patch.object(Image.Image, 'save') as save:
                    refresh.refresh_demo(*job)
                    save.assert_not_called()
            previous = (png.read_bytes(), jpg.read_bytes())
            for bad in (b'HTML', data[:80], TimeoutError()):
                with patch.object(refresh, 'request', side_effect=[bad]):
                    refresh.refresh_demo(*job)
                self.assertEqual((png.read_bytes(), jpg.read_bytes()), previous)
            stream = io.BytesIO()
            Image.new('RGB', (800, 400), 'red').save(stream, 'PNG')
            with patch.object(refresh, 'request', return_value=stream.getvalue()):
                with patch.object(Image.Image, 'save', side_effect=OSError):
                    refresh.refresh_demo(*job)
                self.assertEqual((png.read_bytes(), jpg.read_bytes()), previous)
                refresh.refresh_demo(*job)
                self.assertNotEqual(png.read_bytes(), previous[0])
                self.assertNotEqual(jpg.read_bytes(), previous[1])

    def test_installation_requirements(self):
        old = {'minimum_ha': '2025.10.0', 'checked_at': '2025-12-01'}
        with patch.object(refresh, 'request', return_value=b'{"homeassistant":"2026.8.0"}'):
            result = refresh.installation_requirements('HA-Housekeeper', 'main', old)
        self.assertEqual(result['minimum_ha'], '2026.8.0')
        self.assertNotEqual(result['checked_at'], old['checked_at'])
        for bad in (b'{}', b'{"homeassistant":"2026.13.0"}', b'not json'):
            with patch.object(refresh, 'request', return_value=bad):
                self.assertEqual(refresh.installation_requirements('HA-Housekeeper', 'main', old), old)
        with patch.object(refresh, 'request', side_effect=TimeoutError):
            self.assertEqual(refresh.installation_requirements('HA-Housekeeper', 'main', old), old)

        old = {'architectures': ['amd64'], 'checked_at': '2025-12-01'}
        with patch.object(refresh, 'request', return_value=b'arch:\n  - armv7\n  - aarch64'):
            result = refresh.installation_requirements('HA-Apps', 'main', old)
        self.assertEqual(result['architectures'], ['aarch64', 'armv7'])
        for bad in (b'arch: []', b'arch: [unknown]', b'arch: [amd64'):
            with patch.object(refresh, 'request', return_value=bad):
                self.assertEqual(refresh.installation_requirements('HA-Apps', 'main', old), old)

    def test_links_and_sitemap(self):
        static_files = {OUT / path.name for path in (ROOT / 'static').glob('*.html')}
        for path in static_files:
            self.assertEqual(path.read_bytes(), (ROOT / 'static' / path.name).read_bytes())
        pages = {path: Page(path) for path in OUT.rglob('*.html') if path not in static_files}
        self.assertEqual(len(pages), 2*(len(insights.PROJECTS)+3))
        urls = [loc.text for loc in ET.parse(OUT/'sitemap.xml').iterfind('.//{*}loc')]
        self.assertCountEqual(urls, [page.canonical for page in pages.values()])
        for path, page in pages.items():
            for link in page.targets:
                target = (path.parent/link.path).resolve() if link.path else path
                self.assertTrue(target.is_file(), (path, target))
                if link.fragment:
                    self.assertIn(link.fragment, pages[target].ids)

    def test_rss(self):
        for folder, lang in [('', 'de'), ('en', 'en')]:
            channel = ET.parse(OUT/folder/'rss.xml').find('channel')
            self.assertEqual(channel.findtext('language'), lang)
            items = channel.findall('item')
            self.assertTrue(items)
            self.assertEqual(len(items), len({i.findtext('guid') for i in items}))
            for item in items:
                self.assertTrue(item.findtext('link').startswith(('https://','http://')))
                self.assertTrue(item.findtext('pubDate').endswith('GMT'))

    def test_public_export(self):
        self.assertNotIn('"asset_ids"', (OUT/'insights-history.json').read_text())
        self.assertNotIn('YOUTUBE_API_KEY', (OUT/'insights.html').read_text())

    def test_exact_comparison_and_replaced_assets(self):
        days = [dict(date=date, repos={'repo':dict(asset_ids=ids, asset_downloads=count)})
                for date, ids, count in [('2026-01-01',['a'],3), ('2026-01-08',['a','b'],9)]]
        self.assertIsNone(insights.change(days,'repo','asset_downloads',1))
        self.assertEqual(insights.change(days,'repo','asset_downloads',7),6)
        days[-1]['repos']['repo']['asset_ids'] = ['b']
        self.assertIsNone(insights.change(days,'repo','asset_downloads',7))

    def test_container_counts(self):
        def package_page(count):
            return io.BytesIO(f'<span>Total downloads</span> <h3 title="{count}">87.2K</h3>'.encode())

        repos = {'HA-Apps': {}}
        with patch.object(collector.urllib.request, 'urlopen', side_effect=[package_page(87201), package_page(0)]):
            collector.collect_containers(repos, {})
        self.assertEqual(repos['HA-Apps']['container_downloads'], 87201)
        previous = {'repos': repos}
        partial = {'HA-Apps': {}}
        with patch.object(collector.urllib.request, 'urlopen', side_effect=[package_page(90000), io.BytesIO(b'87.2K')]):
            collector.collect_containers(partial, {})
        self.assertIsNone(partial['HA-Apps'].get('container_downloads'))
        self.assertEqual(partial['HA-Apps']['container_amd64'], 90000)
        with patch.object(collector, 'package_downloads', return_value={}):
            collector.collect_containers(partial, previous)
        self.assertEqual(partial, repos)

    def test_container_version_and_windows(self):
        import datetime
        days = [(datetime.date.fromisoformat(collector.DAY) - datetime.timedelta(days=i)).isoformat()
                for i in range(30)]
        page = '<span>Total downloads</span><h3 title="5000">5K</h3>'
        page += ''.join(f'<rect data-date="{day}" data-merge-count="5"></rect>' for day in days)
        page += 'Recent tagged image versions<a>latest</a><a>1.2.3</a></svg>1,234<span>Version downloads</span></li>'
        sample = collector.parse_package(page)
        samples = {'amd64':sample, 'aarch64':dict(sample)}
        result = collector.container_metrics(samples)
        self.assertEqual(result['container_version_downloads'], 2468)
        self.assertEqual(len(result['container_daily']), 30)
        self.assertEqual(sum(result['container_daily'].values()), result['container_30d'])
        self.assertEqual([result[f'container_{n}d'] for n in (1,7,30)], [10,70,300])
        samples['aarch64']['version'] = '1.2.2'
        sample['daily'].pop(days[9])
        result = collector.container_metrics(samples)
        self.assertNotIn('container_version_downloads', result)
        self.assertNotIn('container_30d', result)
        self.assertIsNone(result['container_daily'][days[9]])
        self.assertEqual(result['container_7d'], 70)

    def test_video_counts(self):
        with patch.dict(collector.os.environ, YOUTUBE_API_KEY='fixture'), patch.object(
            collector,'get',return_value={'items':[{'id':'abc','statistics':{'viewCount':'0'}}]}):
            self.assertEqual(collector.videos(), {'abc':{'views':0,'likes':None}})

    def test_repeat_and_missing_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'data').mkdir()
            history = root/'data/insights-history.json'
            with patch.multiple(collector, ROOT=root, HISTORY=history, PROJECTS=[{'repos':['demo']}]), \
                 patch.object(collector,'analytics',return_value={}), patch.object(collector,'videos',return_value={}), \
                 patch.object(collector,'api',side_effect=[[{'name':'demo','stargazers_count':9}],[],[]]), \
                 patch.object(collector,'releases',return_value=[dict(tag_name='v1', published_at='2026-01-01T00:00:00Z',
                    html_url='https://github.com/example/demo/releases/tag/v1')]):
                for day in ['2026-01-01','2026-01-01','2026-01-03']:
                    with patch.object(collector,'DAY',day):
                        collector.main()
            days = json.loads(history.read_text())['days']
            self.assertEqual([d['repos']['demo']['stars'] for d in days], [9,None])
            with patch.object(news,'DATA',root/'data'):
                (root/'data/news.json').write_text('[]')
                project = dict(id='demo',name='Demo',repos=['demo'],en=dict(description='Text'))
                self.assertEqual(news.entries('en',[project],{})[0][2], 'Demo v1')

    def test_release_summaries(self):
        url = 'https://github.com/example/demo/releases/tag/v1.0.0'
        release = dict(html_url=url, tag_name='v1.0.0', published_at='2026-01-01T00:00:00Z',
                       body='- The dashboard now shows the battery level of each device.')
        texts = {'de': 'Das Dashboard zeigt den Batteriestand jedes Geräts.', 'en': release['body'][2:]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(news, 'DATA', Path(tmp)):
            archive = news.DATA / 'releases.json'
            archive.write_text(json.dumps({url: dict(repo='demo', tag='v1.0.0', published=release['published_at'])}))
            (news.DATA / 'news.json').write_text('[]')
            sources = [f'## 1.0.0\n### {section}\n- {texts[lang]}\n'.encode()
                       for lang, section in [('de', 'Neu'), ('en', 'New')]]
            with patch.object(collector, 'releases', return_value=[release]), \
                 patch.object(refresh, 'request', side_effect=sources) as request:
                release_summaries.main()
                release_summaries.main()
            self.assertEqual(request.call_count, 2)
            project = dict(id='demo', name='Demo', repos=['demo'])
            repos = {'demo': {'release': release}}
            for lang in ('de', 'en'):
                self.assertEqual(news.entries(lang, [project], repos)[0][3], texts[lang])
                self.assertEqual(news.update_history('demo', lang, repos)[0][1], texts[lang])
                news.render(news.DATA, 'https://example.org/', lang, [project], repos)
                self.assertEqual(ET.parse(news.DATA / 'rss.xml').findtext('channel/item/description'), texts[lang])
            (news.DATA / 'release-notes.json').write_text(json.dumps({'demo': {'v1.0.0': {'de': 'Redaktion'}}}))
            self.assertEqual(news.entries('de', [project], repos)[0][3], 'Redaktion')
            self.assertEqual(news.entries('en', [project], repos)[0][3], texts['en'])

    def test_unverified_release_summaries_are_withheld(self):
        body = '- A double-click on the legend shows only the selected series.'
        sections = {'de': '### Neu\n- Ein Doppelklick zeigt nur die ausgewählte Reihe an.',
                    'en': '### New\n' + body}
        self.assertIsNone(release_summaries.select_excerpts(body, dict(sections, de='')))
        self.assertIsNone(release_summaries.select_excerpts(body, dict(sections, de=sections['de'] + '\n- Extra')))
        self.assertIsNone(release_summaries.select_excerpts('- Unrelated change', sections))
        self.assertIsNone(release_summaries.select_excerpts(body, dict(sections, de=sections['en'])))
        self.assertEqual(release_summaries.version_section('## 1.0.1\n- Newer', 'v1.0.0'), '')
        with tempfile.TemporaryDirectory() as tmp, patch.object(news, 'DATA', Path(tmp)):
            self.assertEqual(news.release_notes({'url': {'repo': 'demo', 'tag': 'v1.0.0',
                                                         'summary': {'de': 'Alt', 'en': 'Old'}}}), {})

    def test_audi_commit_notes_require_matching_tag_and_topic(self):
        base = 'https://github.com/bertel2020/HA-audi_connect'
        tag = 'v1.2.0'
        body = (f'# [1.2.0]({base}/compare/v1.1.0...{tag}) (2026-12-01)\n'
                f'* add entities for new charging profiles ([abcdef0]({base}/commit/{"a"*40}))')
        sections = {
            'de': '**Neu**\n- **Ladeprofile:** Neue Ladeprofile erscheinen beim nächsten Abruf.',
            'en': '**New**\n- **Charging profiles:** New charging profiles appear on the next poll.',
        }
        match = release_summaries.audi_commit_excerpts
        self.assertEqual(match(tag, body, sections), {
            'de': 'Ladeprofile: Neue Ladeprofile erscheinen beim nächsten Abruf.',
            'en': 'Charging profiles: New charging profiles appear on the next poll.',
        })
        self.assertIsNone(match('v1.3.0', body, sections))
        self.assertIsNone(match(tag, body.replace('charging profiles', 'vehicles'), sections))
        self.assertIsNone(match(tag, body.replace('/commit/', '/issues/'), sections))
        self.assertIsNone(match(tag, body, dict(sections, de='')))

    def test_zeitarchiv_app_highlights(self):
        app = {'app_version': '1.72.0', 'branch': 'main'}
        project = {'id': 'zeitarchiv', 'name': 'Zeitarchiv', 'repos': ['HA-Apps', 'HA-Zeitarchiv']}
        documents = {
            'de': '## 1.72.0 - 2026-12-29\n### Das Wichtigste\n- **Daten**: Neue Ansicht für Zähler\n',
            'en': '## 1.72.0 - 2026-12-29\n### Highlights\n- **Data**: New view for meters\n',
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(news, 'DATA', Path(tmp)):
            (news.DATA / 'news.json').write_text('[]')
            (news.DATA / 'snapshot.json').write_text(json.dumps({'repos': {'HA-Apps': app}}))
            with patch.object(refresh, 'request', side_effect=[v.encode() for v in documents.values()]) as fetch:
                release_summaries.update_app_news()
                release_summaries.update_app_news()
            self.assertEqual(fetch.call_count, 2)
            for lang in ('de', 'en'):
                entries = news.entries(lang, [project], {'HA-Apps': app})
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0][1], 'zeitarchiv-app-1-72-0')
                self.assertEqual(entries[0][3], news.update_history('HA-Apps', lang, {'HA-Apps': app})[0][1])
                news.render(news.DATA, 'https://example.org/', lang, [project], {'HA-Apps': app})
                self.assertEqual(ET.parse(news.DATA / 'rss.xml').findtext('channel/item/description'), entries[0][3])
            editorial = news.stories()[0]
            editorial['de'][1] = 'Redaktion'
            (news.DATA / 'news.json').write_text(json.dumps([editorial]))
            self.assertEqual([s['de'][1] for s in news.stories()], ['Redaktion'])
        with self.assertRaises(ValueError):
            release_summaries.app_story('1.72.0', dict(documents, en=''))
        with self.assertRaises(ValueError):
            release_summaries.app_story('1.72.0', dict(documents, en=documents['en'].replace('12-29', '12-28')))
