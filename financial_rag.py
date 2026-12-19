"""Original exact-figure financial retrieval, with honestly labeled fake reranking."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import re

EDITION = 'jev'
ROOT = Path(__file__).resolve().parent
FIELDS = ('doc_id', 'issuer', 'fiscal_year', 'metric', 'value', 'scale', 'currency', 'page', 'row', 'footnote')
METRICS = {'revenue': ('revenue', 'sales'), 'operating_income': ('operating income', 'operating profit'),
           'net_income': ('net income', 'net earnings')}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


@dataclass(frozen=True)
class Fact:
    doc_id: str
    issuer: str
    fiscal_year: int
    metric: str
    value: str
    scale: str
    currency: str
    page: int
    row: int
    footnote: str

    @property
    def identity(self):
        return 'fact_' + digest(asdict(self))

    @property
    def text(self):
        return f'{self.issuer} fiscal year {self.fiscal_year}: {self.metric.replace("_", " ")} = {self.value} {self.scale} {self.currency}. Footnote: {self.footnote}'


class Corpus:
    def __init__(self, rows):
        if not isinstance(rows, list) or len(rows) > 1000:
            raise ValueError('corpus_bound')
        facts = {}
        positions = {}
        for raw in rows:
            if (not isinstance(raw, dict) or set(raw) != set(FIELDS)
                    or not all(isinstance(v, str) for v in raw.values())
                    or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', raw['doc_id'])
                    or not re.fullmatch(r'[A-Z]{2,8}', raw['issuer'])
                    or not re.fullmatch(r'(?:19|20)[0-9]{2}', raw['fiscal_year'])
                    or raw['metric'] not in METRICS or raw['scale'] not in {'million', 'thousand', 'units'}
                    or raw['currency'] not in {'USD', 'EUR'}
                    or not re.fullmatch(r'[1-9][0-9]{0,4}', raw['page'])
                    or not re.fullmatch(r'[1-9][0-9]{0,4}', raw['row'])
                    or not 1 <= len(raw['footnote']) <= 300
                    or not re.fullmatch(r'[+-]?[0-9]{1,18}(?:\.[0-9]{1,8})?', raw['value'])):
                raise ValueError('fact_schema')
            value = Decimal(raw['value'])
            if not value.is_finite():
                raise ValueError('nonfinite_fact')
            fact = Fact(**{**raw, 'fiscal_year': int(raw['fiscal_year']), 'page': int(raw['page']),
                           'row': int(raw['row']), 'value': format(value, 'f')})
            position = (fact.doc_id, fact.page, fact.row)
            if position in positions and positions[position] != fact.identity:
                raise ValueError('source_position_conflict')
            positions[position] = fact.identity
            facts[fact.identity] = fact
        self.facts = tuple(facts[k] for k in sorted(facts))
        self.identity = digest([asdict(f) for f in self.facts])

    @classmethod
    def from_csv(cls, path):
        path = Path(path)
        if path.stat().st_size > 1048576:
            raise ValueError('corpus_size')
        with path.open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != FIELDS:
                raise ValueError('csv_header')
            return cls(list(reader))

    def chunks(self, strategy='table', window=12):
        if strategy not in {'fixed', 'table'} or type(window) is not int or not 8 <= window <= 128:
            raise ValueError('chunking_config')
        chunks = []
        for fact in self.facts:
            terms = fact.text.split()
            spans = [(0, len(terms))] if strategy == 'table' else [(start, min(start + window, len(terms))) for start in range(0, len(terms), window)]
            for start, end in spans:
                chunks.append({'candidate_id': 'chunk_' + digest([fact.identity, strategy, start, end]),
                               'text': ' '.join(terms[start:end]), 'fact_id': fact.identity,
                               'complete_fact': start == 0 and end == len(terms),
                               'issuer': fact.issuer, 'fiscal_year': fact.fiscal_year, 'metric': fact.metric})
        return chunks


class OfflineFakeScorer:
    """Five-level fixture rubric; neither a CrossEncoder nor a Jev measurement."""
    def __init__(self, response=None):
        self.script = canonical(response)
        if len(self.script) > 65536:
            raise ValueError('score_response_bound')

    def score(self, candidates, metric):
        response = json.loads(self.script)
        if response == {'error': 'timeout'}:
            raise TimeoutError('fake_timeout')
        if response is not None:
            return response
        return [{'candidate_id': c['candidate_id'], 'score': 4 if c['metric'] == metric and c['complete_fact'] else 1,
                 'confidence': .75} for c in candidates]


def validate_scores(response, candidates):
    known = {c['candidate_id'] for c in candidates}
    scores = {}
    if not isinstance(response, list) or len(response) != len(known):
        raise ValueError('score_coverage')
    for item in response:
        if (not isinstance(item, dict) or set(item) != {'candidate_id', 'score', 'confidence'}
                or not isinstance(item['candidate_id'], str) or item['candidate_id'] not in known
                or item['candidate_id'] in scores
                or type(item['score']) not in (int, float) or not math.isfinite(item['score']) or not 0 <= item['score'] <= 4
                or type(item['confidence']) not in (int, float) or not math.isfinite(item['confidence']) or not 0 <= item['confidence'] <= 1):
            raise ValueError('score_schema')
        scores[item['candidate_id']] = item['score']
    return scores


def ask(corpus, question, *, variant='table_fake_rerank', scorer=None, scoring='offline_fake'):
    if (not isinstance(corpus, Corpus) or not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000
            or variant not in {'fixed', 'table', 'table_fake_rerank'}
            or scorer is not None and not isinstance(scorer, OfflineFakeScorer)):
        raise ValueError('query_schema')
    result = {'status': 'abstained', 'reason': 'ambiguous_or_missing_query_scope', 'answer': '', 'citations': [],
              'backend': ('offline_pair_stub' if EDITION == 'crossencoder' else 'offline_rubric_stub') if variant == 'table_fake_rerank' else 'lexical_no_rerank',
              'variant': variant, 'corpus_id': corpus.identity, 'scorer_requests': 0, 'live_api_called': False}
    if scoring != 'offline_fake':
        result.update(status='provider_unavailable', reason='real_' + EDITION + '_adapter_not_configured', backend='unavailable')
        return result
    years = set(re.findall(r'\b(?:19|20)[0-9]{2}\b', question))
    issuers = {f.issuer for f in corpus.facts if re.search(r'\b' + re.escape(f.issuer) + r'\b', question, re.I)}
    metrics = {metric for metric, aliases in METRICS.items() if any(alias in question.lower() for alias in aliases)}
    if len(years) != 1 or len(issuers) != 1 or len(metrics) != 1:
        return result
    year, issuer, metric = int(next(iter(years))), next(iter(issuers)), next(iter(metrics))
    matching = [f for f in corpus.facts if f.issuer == issuer and f.fiscal_year == year and f.metric == metric]
    if not matching:
        result['reason'] = 'fact_not_in_corpus'
        return result
    if len({(f.value, f.scale, f.currency) for f in matching}) > 1:
        result['reason'] = 'conflicting_financial_facts'
        return result
    query = set(re.findall(r'[a-z0-9]+', question.lower()))
    candidates = [c for c in corpus.chunks('fixed' if variant == 'fixed' else 'table') if c['issuer'] == issuer and c['fiscal_year'] == year]
    candidates.sort(key=lambda c: (-len(query & set(re.findall(r'[a-z0-9]+', c['text'].lower()))), c['candidate_id']))
    candidates = candidates[:8]
    result['candidate_ids'] = [c['candidate_id'] for c in candidates]
    if variant == 'table_fake_rerank' and candidates:
        result['scorer_requests'] = 1
        try:
            scores = validate_scores((scorer or OfflineFakeScorer()).score(candidates, metric), candidates)
            candidates = sorted(candidates, key=lambda c: (-scores[c['candidate_id']], c['candidate_id']))
        except (ValueError, TypeError, KeyError, TimeoutError):
            result.update(status='provider_unavailable', reason='scorer_invalid_or_unavailable')
            return result
    # Evidence must carry an intact row, never merely a numerical fragment.
    selected = candidates[:3]
    eligible = {f.identity: f for f in matching}
    complete = [c for c in selected if c['complete_fact'] and c['fact_id'] in eligible]
    if not complete:
        result['reason'] = 'intact_fact_not_retrieved'
        return result
    fact = eligible[complete[0]['fact_id']]
    result.update(status='answered', reason='validated_exact_financial_row', answer=fact.text,
                  value=fact.value, scale=fact.scale, currency=fact.currency, fiscal_year=fact.fiscal_year,
                  issuer=fact.issuer, metric=fact.metric,
                  citations=[{'fact_id': fact.identity, 'doc_id': fact.doc_id, 'page': fact.page,
                              'row': fact.row, 'footnote': fact.footnote}])
    return result


def evaluate(corpus, cases):
    experiments = []
    for variant in ('fixed', 'table', 'table_fake_rerank'):
        outcomes = []
        for case in cases:
            result = ask(corpus, case['question'], variant=variant)
            expected = case['expected']
            valid = result['status'] == expected['status'] and all(result.get(k) == v for k, v in expected.items() if k != 'status')
            if expected['status'] == 'answered':
                valid = valid and bool(result['citations']) and result['citations'][0]['doc_id'] == case['doc_id']
            outcomes.append({'id': case['id'], 'passed': valid, 'status': result['status'], 'reason': result['reason']})
        experiments.append({'variant': variant, 'correct': sum(o['passed'] for o in outcomes), 'cases': len(cases), 'outcomes': outcomes})
    return {'cases': len(cases), 'passed': experiments[-1]['correct'], 'experiments': experiments,
            'corpus_id': corpus.identity, 'dataset_id': digest(cases), 'edition': EDITION,
            'limit': 'Exact synthetic figure/year/unit/citation checks. No CrossEncoder, Jev, learned semantic chunking or RAGAS model measurements.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', default=str(ROOT / 'data/filings.csv'))
    commands = parser.add_subparsers(dest='command', required=True)
    query = commands.add_parser('ask')
    query.add_argument('question')
    query.add_argument('--variant', choices=['fixed', 'table', 'table_fake_rerank'], default='table_fake_rerank')
    query.add_argument('--scoring', choices=['offline_fake', EDITION], default='offline_fake')
    commands.add_parser('evaluate')
    args = parser.parse_args(argv)
    try:
        corpus = Corpus.from_csv(args.corpus)
        if args.command == 'evaluate':
            path = ROOT / 'data/evaluation.json'
            if path.stat().st_size > 1048576:
                raise ValueError('evaluation_size')
            result = evaluate(corpus, json.loads(path.read_text(encoding='utf-8')))
        else:
            result = ask(corpus, args.question, variant=args.variant, scoring=args.scoring)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return int(result['passed'] != result['cases']) if args.command == 'evaluate' else int(result['status'] == 'provider_unavailable')
    except (ValueError, InvalidOperation, TypeError, KeyError, OSError, RecursionError):
        print(json.dumps({'status': 'failed', 'reason': 'invalid_input_or_corpus_unavailable'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
