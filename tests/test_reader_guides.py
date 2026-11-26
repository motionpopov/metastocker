import copy
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'seo'))
from build_blog import validate
from related_guides import related_guides
from worked_examples import check_worked_examples


class ReaderGuides(unittest.TestCase):
    def test_product_dossier_matches_initial_model_and_local_batch_control(self):
        code = (ROOT / 'app.js').read_text()
        constant = re.search(r'const DEFAULT_AI_MODEL = (\w+);', code)[1]
        model_id = re.search(rf"const {constant} = '([^']+)';", code)[1]
        label = re.search(rf'<option value="{re.escape(model_id)}">([^<]+)</option>', (ROOT / 'index.html').read_text())[1]
        facts = json.loads((ROOT / 'seo/sources.json').read_text())['metastocker']['facts']
        self.assertIn(f'The initial model is {label}', facts)
        self.assertIn('share one loaded model', facts)

    def test_csv_keeps_empty_cells_and_quoted_commas_in_translations(self):
        example = 'filename,title,keywords\na.jpg,A cup,"cup,mug"\nb.jpg,A spoon,'
        article = {lang: {'sections': [{'example': example}]} for lang in ('en', 'ru', 'bn', 'hi')}
        topic = {'brief': 'Give a copyable CSV with a blank keyword cell.'}
        check_worked_examples(article, topic)
        for bad in (example.replace('"cup,mug"', 'cup,mug'), example.replace('A spoon,', 'A spoon,missing'),
                    'filename;title;keywords\na.jpg;A cup;cup,mug\nb.jpg;A spoon;', 'Just inspect the table.'):
            changed = copy.deepcopy(article)
            changed['hi']['sections'][0]['example'] = bad
            with self.assertRaises(ValueError):
                check_worked_examples(changed, topic)

    def test_single_untranslated_bullet_is_caught_inside_a_complete_translation(self):
        post = json.loads((ROOT / 'content/posts/local-ai-photo-privacy.json').read_text())
        post['bn']['sections'][0]['bullets'][0] = 'Установите модель и проверьте результат на одном изображении.'
        sources = json.loads((ROOT / 'seo/sources.json').read_text())
        schema = json.loads((ROOT / 'seo/article.schema.json').read_text())
        with self.assertRaisesRegex(ValueError, 'bn: wrong language'):
            validate(post, sources, schema, complete=True)

    def test_links_follow_a_task_even_across_categories(self):
        topics = {s: {'intent': q} for s, q in (
            ('key-purpose', 'Why does an app ask for a personal API key?'),
            ('obtain-key', 'Where can I generate my credentials?'),
            ('csv-preview', 'How do I import a delimited spreadsheet?'))}
        posts = [{'slug': s} for s in reversed(topics)]
        links = related_guides(posts, [['key-purpose', 'unpublished-guide', 'obtain-key']], topics)
        self.assertEqual([p['slug'] for p in links['key-purpose']], ['obtain-key'])
        self.assertEqual(links['csv-preview'], [])
