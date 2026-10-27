"""Offline bibliography checks. No model, network, secrets or third-party packages."""
import argparse
from collections import defaultdict
from datetime import date
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlparse


def canonical_doi(value):
    value = str(value or '').strip()
    if value.lower().startswith(('https://', 'http://')):
        parsed = urlparse(value)
        if parsed.hostname not in ('doi.org', 'dx.doi.org') or parsed.username or parsed.password:
            return None
        value = unquote(parsed.path.lstrip('/'))
    value = re.sub(r'^doi:\s*', '', value, flags=re.I).lower()
    return value if re.fullmatch(r'10\.\d{4,9}/\S+', value) else None


def title_key(value):
    text = unicodedata.normalize('NFKC', value).casefold()
    return ' '.join(re.findall(r'\w+', text))


def audit(records, year=None):
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError('Input must be an array of objects.')
    year = date.today().year if year is None else year
    results, dois, titles = [], defaultdict(list), defaultdict(list)
    for index, record in enumerate(records, 1):
        title = record.get('title')
        title = title.strip() if isinstance(title, str) else ''
        doi = canonical_doi(record.get('doi') or record.get('DOI'))
        issues = []
        if not title:
            issues.append('missing_title')
        if not doi:
            issues.append('missing_or_invalid_doi')
        published = record.get('year')
        if type(published) is not int or not 1600 <= published <= year:
            issues.append('invalid_or_future_year')
        abstract = record.get('abstract')
        if not isinstance(abstract, str) or not abstract.strip():
            issues.append('missing_abstract')
        if doi:
            dois[doi].append(index)
        if title_key(title):
            titles[title_key(title)].append(index)
        results.append({'row': index, 'title': title or '(untitled)', 'doi': doi,
                        'year': published, 'issues': issues,
                        'evidence': 'Metadata only; full text and DOI resolution not checked.'})
    duplicates = []
    for kind, grouped in [('same_doi', dois), ('similar_title', titles)]:
        for key, rows in grouped.items():
            if len(rows) > 1:
                duplicates.append({'kind': kind, 'key': key, 'rows': rows})
                for row in rows:
                    results[row - 1]['issues'].append(kind)
    return {'total': len(results), 'needs_review': sum(bool(r['issues']) for r in results),
            'duplicates': duplicates, 'records': results}


def cell(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\n', ' ').replace('\r', ' ')


def markdown(result):
    lines = ['# Bibliography evidence audit', '',
             f"Records: {result['total']} · Need review: {result['needs_review']}", '',
             'Checks metadata completeness and duplicate candidates. Does not verify scientific quality, DOI existence, or article results. Similar titles may be different editions; do not auto-delete.', '',
             '| Row | Title | DOI | Year | Review flags |', '| --- | --- | --- | --- | --- |']
    for r in result['records']:
        lines.append('| ' + ' | '.join(cell(v) for v in [r['row'], r['title'], r['doi'] or '—', r['year'], ', '.join(r['issues']) or 'No rule-based flags']) + ' |')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON array: title, doi, year, abstract')
    parser.add_argument('--out', type=Path, default=Path('report'))
    parser.add_argument('--strict', action='store_true', help='Exit 1 when review flags exist (for CI).')
    args = parser.parse_args(argv)
    try:
        result = audit(json.loads(args.input.read_text(encoding='utf-8-sig')))
        targets = [args.out / 'audit.json', args.out / 'audit.md']
        if args.input.resolve() in [p.resolve() for p in targets]:
            raise ValueError('Output would overwrite the input file.')
        args.out.mkdir(parents=True, exist_ok=True)
        targets[0].write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        targets[1].write_text(markdown(result), encoding='utf-8')
    except (OSError, ValueError) as error:
        print(f'Cannot audit: {error}', file=sys.stderr)
        return 2
    print(f"{result['total']} records; {result['needs_review']} need review. Report: {targets[1]}")
    return 1 if args.strict and result['needs_review'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
