# Development checklist — Financial RAG with Jev Score

Status: tested original offline MVP. The detailed checklist below remains the broader release plan; unchecked live-provider and production work is not claimed complete.

Reference: [The Gen Academy / 2B-Financial-RAG-Jev](https://github.com/The-Gen-Academy/2B-Financial-RAG-Jev), revision `4db1c526c80e6de94a1cd95034334f50eddf36df`; local source `D:\AI-Portfolio\reference-repos\2B2`. No reuse license was found in audited tracked files. Preserve attribution, implement independently and do not copy the notebook or inherited metrics.

## 1. Financial evidence and adapter contracts — offline

- [ ] Write original synthetic filing/table fixtures with explicit company, fiscal year, unit, scale and source location. Use the same original evaluation contract as the CrossEncoder project for fair comparison while keeping separate workspaces.
- [ ] Define an immutable dataset manifest with pinned document IDs/hashes and, for later SEC data, issuer/form/accession ID. Do not fetch an unpinned latest-two-filings corpus.
- [ ] Define candidate schema with stable ID, text, dense rank and document/table provenance. Define Jev result schema with candidate ID, bounded score, bounded confidence, rubric version and provider metadata.
- [ ] Create separate `JevScorer` and `OfflineFakeScorer` interfaces/implementations. Every run must state which backend produced scores; offline substitutions must never be called Jev results.
- [ ] Define structured answered/abstained/provider-unavailable outcomes and a clear policy for optional dense-only fallback. Any fallback must be visible in the returned result and metrics.

## 2. Deterministic retrieval and scoring behavior — offline

- [ ] Implement original parsing with table/header/year/unit preservation and token-aware chunk splitting; avoid private wrapper attributes for tokenizer access.
- [ ] Implement idempotent content-hash ingestion with isolated dataset namespaces. Do not delete entire namespaces as routine ingestion.
- [ ] Implement candidate selection, five-level evidence-usefulness rubric, schema validation, stable tie ordering and top-N selection using fixture scores.
- [ ] Reject missing/duplicate/unknown candidate IDs, nonfinite or out-of-range scores and malformed confidence. Preserve original candidate provenance when adding score metadata.
- [ ] Enforce wall-clock/request budgets, bounded retry/backoff and cancellation. Differentiate authentication, rate-limit, malformed-response and unavailable-service failures.
- [ ] Validate answer citations and exact numerical provenance; rerank score/confidence alone must not establish answer truth.

## 3. Provider/data boundaries — offline design first

- [ ] Document that the inspected source's Jev adapter uses `typesafe_sdk.TypeSafeClient.system_one` and sends query plus candidate text to a service. The inherited guide's local/no-key description is inconsistent with code.
- [ ] Restrict eventual live experiments to approved public/synthetic financial inputs. Never log authorization headers or key values; sanitize exception text.
- [ ] Define explicit live-run consent/configuration and usage limits in the CLI. Keep default development/evaluation commands offline.
- [ ] Record rubric, dataset hash, model revisions, candidate count, provider/backend name, request count, failures and latency with every run.

## 4. Dependencies and credentials — later, opt-in

- [ ] Select compatible Python versions and lock original dependencies. Candidate components: Pydantic, pytest, local embedding/tokenizer libraries, optional LangChain/Pinecone, and a current verified TypeSafe SDK.
- [ ] Verify SDK response/authentication/timeout behavior against official provider documentation when integration begins; the reference install/upgrade cells and forced `--no-deps` package override are not a lockfile.
- [ ] Jev service integration requires `TYPESAFE_API_KEY`; no key is needed by offline fixtures. Missing credentials must produce an explicit unavailable state.
- [ ] Optional Pinecone integration requires `PINECONE_API_KEY` and a validated isolated index/namespace. The reference MPNet configuration uses 768 dimensions.
- [ ] Local embedding setup may use `sentence-transformers/multi-qa-mpnet-base-cos-v1` with a pinned model revision and explicit token window. Download only during an approved setup step and review model terms.
- [ ] Optional OpenAI generation/RAGAS evaluation requires `OPENAI_API_KEY` and compatible evaluation packages. The reference also expects `HUGGINGFACEHUB_API_TOKEN`; document whether the selected original model actually needs it.
- [ ] Keep SEC downloading and its configured contact identity separate from application startup; pin accession IDs and preserve evidence hashes.

## 5. Meaningful acceptance suite and comparison

- [ ] Create at least 10 original labeled questions with correct values/years/units and negative controls for wrong company/year, missing facts, conflicting tables and insufficient evidence.
- [ ] Exercise successful scoring, empty candidate list, malformed/partial response, score ties, missing credentials, authentication failure, rate limit, timeout and provider outage entirely with fixtures first.
- [ ] Assert visible backend/fallback metadata, preserved source IDs and no accidental claim of Jev measurement from fake scores.
- [ ] Measure retrieval with and without real Jev on the same pinned dataset only after an authorized live run. Evaluate confidence calibration against labels; storing confidence is not calibration.
- [ ] Report exact figure/year/unit correctness, citation validity, retrieval quality, latency, provider failures and usage separately. Do not copy Academy metrics into the original README.

## 6. Release gate

- [ ] Original implementation and offline suite pass in a documented clean environment with no keys/network required for the default path.
- [ ] Live Jev support is either independently verified with reproducible artifacts or clearly marked unverified/disabled; no fabricated service results.
- [ ] Package/model/data reuse terms, reference attribution, secret handling, README limitations and budget behavior are reviewed.
- [ ] Remove `NOT_READY_FOR_PUBLICATION` only when these gates have evidence. Publication remains a separate future task.


## Verified offline delivery

- [x] Original `financial_rag.py` application and synthetic fixtures implemented.
- [x] 12 automated tests pass; 16/16 labeled synthetic cases match.
- [x] README, empty .env.example, .gitignore and offline evidence are present.
- [x] No source copying, package installation or paid/provider call.
- [ ] Live dependencies, real-provider quality and publication gates remain pending.


## Offline publication preparation

The broad integration checklist above remains a development plan. Publishing an honestly labeled offline MVP is a narrower release scope. See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) for concrete local checks, pending owner sign-off and hosted-CI verification. Real models/providers remain incomplete and are not prerequisites for calling this specific release an offline simulation.
