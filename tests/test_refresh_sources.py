import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'seo'))
from refresh_sources import opened_source, refresh


class OfficialSourceFallback(unittest.TestCase):
    def test_each_blocked_page_gets_its_own_web_open(self):
        sources = json.loads((ROOT / 'seo/sources.json').read_text())
        expected = ['adobe-csv', 'adobe-upload']
        requested = []
        reference = None

        def run(args, **kwargs):
            if args[-1] == sources['envato-upload']['url']:
                return subprocess.CompletedProcess(args, 0, b'<main>' + b'Official documentation. ' * 20 + b'</main>')
            return subprocess.CompletedProcess(args, 22, b'')

        def remote(host, args, **kwargs):
            nonlocal reference
            if '--output-schema' in args:
                reference = json.loads(kwargs['input'].decode().splitlines()[-1])
                requested.append(reference['id'])
                event = {'type': 'item.completed', 'item': {'type': 'web_search',
                         'action': {'type': 'other'}, 'query': reference['url']}}
                return subprocess.CompletedProcess(args, 0, json.dumps(event).encode())
            if args[4] == 'cat':
                row = {field: reference[field] for field in ('id', 'url', 'facts')}
                return subprocess.CompletedProcess(args, 0, json.dumps(dict(row, verified=True)).encode())
            return subprocess.CompletedProcess(args, 0, b'')

        with patch('refresh_sources.subprocess.run', side_effect=run), patch('refresh_sources.remote', side_effect=remote):
            verified = refresh({'category': 'exports', 'slug': 'stock-csv-empty-fields'}, sources)

        self.assertEqual(requested, expected)
        self.assertEqual({verified[key]['method'] for key in expected}, {'official-page-web-search'})
        self.assertEqual(verified['envato-upload']['method'], 'official-page-https')

    def test_search_mention_and_similar_url_are_not_page_open_evidence(self):
        url = 'https://helpx.adobe.com/stock/upload.html'
        event = {'type': 'item.completed', 'item': {'type': 'web_search',
                 'query': f'guide for {url}', 'action': {'type': 'search', 'query': url}}}
        self.assertFalse(opened_source(event, url))
        event['item'].update(query=url + '.old', action={'type': 'other'})
        self.assertFalse(opened_source(event, url))
        event['item']['action'] = {'type': 'open_page', 'url': url}
        self.assertTrue(opened_source(event, url))
