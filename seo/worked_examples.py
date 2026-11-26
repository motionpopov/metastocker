"""Validate the literal CSV examples in a new guide before editorial approval."""
import csv
from io import StringIO
import re


def csv_examples(article, lang):
    blocks = []
    for section in article[lang]['sections']:
        example = section['example'].strip()
        header = re.match(r'^"?(?:filename|file name)"?([,;\t])', example, re.I)
        if header is None:
            continue
        delimiter = header.group(1)
        try:
            rows = list(csv.reader(StringIO(example), delimiter=delimiter, strict=True))
        except csv.Error as error:
            raise ValueError(f'{lang}: invalid CSV example: {error}') from error
        if len(rows) < 2 or any(len(row) != len(rows[0]) for row in rows[1:]):
            raise ValueError(f'{lang}: CSV example must have data and a consistent column count')
        blocks.append((delimiter, rows))
    return blocks


def check_worked_examples(article, topic):
    reference = csv_examples(article, 'en')
    if 'copyable csv' in topic['brief'].lower() and not reference:
        raise ValueError('Place the promised copyable CSV in an example field, starting with its filename header.')
    for lang in ('ru', 'bn', 'hi'):
        if csv_examples(article, lang) != reference:
            raise ValueError(f'{lang}: preserve the headers, columns and values of the English CSV example')
