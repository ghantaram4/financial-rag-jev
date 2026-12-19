"""Original exact numerical evidence, chunk-boundary and scorer contracts."""
import copy
import csv
from contextlib import redirect_stdout
import io
import json
import unittest

import financial_rag as app


class FinancialTests(unittest.TestCase):
    def setUp(self):
        with (app.ROOT / 'data/filings.csv').open(encoding='utf-8', newline='') as stream:
            self.rows = list(csv.DictReader(stream))
        self.corpus = app.Corpus(self.rows)

    def test_sixteen_exact_labeled_cases(self):
        cases = json.loads((app.ROOT / 'data/evaluation.json').read_text(encoding='utf-8'))
        self.assertEqual(len(cases), 16)
        for case in cases:
            with self.subTest(case=case['id']):
                report = app.evaluate(self.corpus, [case])
                self.assertEqual(report['passed'], 1, report)

    def test_company_year_scale_currency_and_location_all_match(self):
        result = app.ask(self.corpus, 'ACRN 2025 revenue?')
        self.assertEqual(result['value'], '125.50')
        self.assertEqual(result['scale'], 'million')
        self.assertEqual(result['currency'], 'USD')
        self.assertEqual(result['fiscal_year'], 2025)
        self.assertEqual(result['issuer'], 'ACRN')
        self.assertEqual(result['citations'][0]['doc_id'], 'ACRN-2025')
        self.assertEqual(result['citations'][0]['row'], 1)
        other = app.ask(self.corpus, 'BCON 2024 revenue?')
        self.assertEqual(other['value'], '780.00')
        self.assertEqual(other['currency'], 'EUR')

    def test_fixed_chunks_never_let_a_number_fragment_count_as_full_evidence(self):
        chunks = self.corpus.chunks('fixed')
        self.assertTrue(any(not c['complete_fact'] for c in chunks))
        result = app.ask(self.corpus, 'ACRN 2025 revenue?', variant='fixed')
        self.assertEqual(result['status'], 'abstained')
        self.assertEqual(result['reason'], 'intact_fact_not_retrieved')
        self.assertEqual(app.ask(self.corpus, 'ACRN 2025 revenue?', variant='table')['status'], 'answered')

    def test_idempotent_reordered_ingestion_and_metadata_not_mutated(self):
        before = copy.deepcopy(self.rows)
        self.assertEqual(app.Corpus(self.rows[::-1] + [self.rows[0]]).identity, self.corpus.identity)
        app.ask(self.corpus, 'ACRN 2025 revenue?')
        self.assertEqual(self.rows, before)

    def test_conflicting_values_or_scales_abstain(self):
        for changes in ({'value': '999'}, {'scale': 'thousand'}, {'currency': 'EUR'}):
            conflicting = dict(self.rows[0], doc_id='other-filing', **changes)
            corpus = app.Corpus(self.rows + [conflicting])
            query = f"{self.rows[0]['issuer']} {self.rows[0]['fiscal_year']} {self.rows[0]['metric'].replace('_', ' ')}?"
            self.assertEqual(app.ask(corpus, query)['reason'], 'conflicting_financial_facts')

    def test_invalid_table_fields_exponent_and_nonfinite_values_rejected(self):
        for changes in ({'value': 'NaN'}, {'value': '1e999999999'}, {'value': 'Infinity'},
                        {'scale': 'billions'}, {'currency': 'UNKNOWN'}, {'fiscal_year': '2025-26'}, {'row': '0'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                app.Corpus([{**self.rows[0], **changes}])

    def test_scorer_requires_complete_known_unique_candidate_ids(self):
        candidates = self.corpus.chunks('table')[:2]
        good = [{'candidate_id': c['candidate_id'], 'score': 4, 'confidence': .8} for c in candidates]
        for response in (good[:1], [good[0], good[0]], [dict(good[0], candidate_id='unknown'), good[1]],
                         [dict(good[0], score=float('nan')), good[1]], [dict(good[0], confidence=2), good[1]],
                         [dict(good[0], score=True), good[1]]):
            with self.assertRaises(ValueError):
                app.validate_scores(response, candidates)
        self.assertEqual(len(app.validate_scores(good, candidates)), 2)

    def test_scorer_timeout_is_unavailable_with_no_hidden_fallback(self):
        result = app.ask(self.corpus, 'ACRN 2025 revenue?', scorer=app.OfflineFakeScorer({'error': 'timeout'}))
        self.assertEqual(result['status'], 'provider_unavailable')
        self.assertEqual(result['answer'], '')
        self.assertEqual(result['scorer_requests'], 1)

    def test_real_adapter_refuses_without_model_download_or_paid_call(self):
        result = app.ask(self.corpus, 'ACRN 2025 revenue?', scoring=app.EDITION)
        self.assertEqual(result['status'], 'provider_unavailable')
        self.assertEqual(result['scorer_requests'], 0)
        self.assertFalse(result['live_api_called'])
        self.assertNotIn(app.EDITION, app.ask(self.corpus, 'ACRN 2025 revenue?')['backend'])

    def test_wrong_scope_missing_metric_and_multi_year_are_not_substituted(self):
        for question in ('ACRN 2023 revenue?', 'ACRN 2025 dividends?', 'ACRN revenue?',
                         'ACRN 2024 and 2025 revenue?', 'ACRN BCON 2025 revenue?'):
            result = app.ask(self.corpus, question)
            self.assertEqual(result['status'], 'abstained')
            self.assertEqual(result['citations'], [])

    def test_deterministic_order_and_empty_corpus(self):
        self.assertEqual(app.ask(self.corpus, 'ACRN 2025 sales?'), app.ask(self.corpus, 'ACRN 2025 sales?'))
        self.assertEqual(app.ask(app.Corpus([]), 'ACRN 2025 revenue?')['status'], 'abstained')

    def test_cli_comparison_reports_three_honestly_named_variants(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = app.main(['evaluate'])
        self.assertEqual(code, 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report['passed'], 16)
        self.assertEqual([e['variant'] for e in report['experiments']], ['fixed', 'table', 'table_fake_rerank'])
        self.assertLess(report['experiments'][0]['correct'], report['experiments'][-1]['correct'])
