import json
import os
from pathlib import Path
import tempfile
import unittest
import auditor


class AuditTests(unittest.TestCase):
    def test_doi_url_normalization_and_untrusted_hosts(self):
        self.assertEqual(auditor.canonical_doi('https://doi.org/10.1234/EXAMPLE'), '10.1234/example')
        self.assertEqual(auditor.canonical_doi(' DOI: 10.1234/EXAMPLE '), '10.1234/example')
        self.assertIsNone(auditor.canonical_doi('https://evil.test/10.1234/x'))
        self.assertIsNone(auditor.canonical_doi('10.1234/has space'))

    def test_duplicates_are_flagged_without_deleting(self):
        r = auditor.audit([{'doi': '10.1234/X', 'title': 'Robot: Planning'}, {'doi': 'https://doi.org/10.1234/x', 'title': 'robot planning'}])
        self.assertEqual(r['total'], 2)
        self.assertEqual([g['kind'] for g in r['duplicates']], ['same_doi', 'similar_title'])

    def test_missing_fields_and_future_year(self):
        r = auditor.audit([{}, {'title': 'x', 'year': 2030}, {'title': 'y', 'year': True}], year=2026)
        self.assertEqual(r['needs_review'], 3)
        self.assertIn('missing_title', r['records'][0]['issues'])
        self.assertIn('invalid_or_future_year', r['records'][1]['issues'])
        self.assertIn('invalid_or_future_year', r['records'][2]['issues'])

    def test_complete_metadata_does_not_claim_quality(self):
        r = auditor.audit([{'title': 'Synthetic', 'doi': '10.1234/test', 'year': 2025, 'abstract': 'Example'}])
        self.assertEqual(r['needs_review'], 0)
        self.assertIn('not checked', r['records'][0]['evidence'])

    def test_bad_input_rejected(self):
        for value in [{}, ['bad'], None]:
            with self.assertRaises(ValueError):
                auditor.audit(value)

    def test_markdown_escapes_source_markup_and_pipes(self):
        text = auditor.markdown(auditor.audit([{'title': '<script>x</script>|next\nrow'}]))
        self.assertNotIn('<script>', text)
        self.assertIn('&#124;', text)

    def test_cli_writes_report_and_strict_exit(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('SELIM_TEST_TMP')) as tmp:
            root = Path(tmp)
            source = root / 'input.json'
            source.write_text(json.dumps([{}]), encoding='utf-8')
            self.assertEqual(auditor.main([str(source), '--out', str(root / 'out'), '--strict']), 1)
            self.assertEqual(json.loads((root / 'out/audit.json').read_text())['total'], 1)
            source.write_text('invalid', encoding='utf-8')
            self.assertEqual(auditor.main([str(source)]), 2)


if __name__ == '__main__':
    unittest.main()
