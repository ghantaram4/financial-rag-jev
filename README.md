# Financial RAG Jev

**Original offline MVP. Not yet published. Real model/provider integrations remain incomplete.**

An original financial evidence retrieval application for fictional fiscal-year CSV tables, with exact decimal values, source locations, chunk-boundary checks and a disabled real jev integration boundary. No investment recommendations are produced.

## Run locally

Requires Python 3.11+ (verified 3.11.9); the offline application and tests use only the Python standard library. No installation, model download, API key or account is needed. From this project directory:

```powershell
python -B financial_rag.py ask "ACRN 2025 revenue?"
python -B financial_rag.py evaluate
python -B -m unittest discover -s tests -v
```

The CLI locates bundled data relative to its own file. Inputs are bounded local CSV tables and JSON cases; invalid input returns a sanitized failure and a nonzero exit code. Evaluation returns nonzero if an expected fixture result fails. Nothing sends messages, submits tickets, modifies remote data or installs packages.

## Architecture and features

1. Validate source CSV headers, issuer/year/metric/value/scale/currency/page/row/footnote fields. Bound decimal sizes; reject nonfinite and exponent payloads.
2. Deduplicate content-hashed immutable facts and preserve source/table locations.
3. Compare fixed twelve-word stress windows, intact table-row chunks, and table-row chunks plus an explicitly fake scorer.
4. Require a unique issuer, fiscal year and supported metric; reject absent or conflicting facts rather than substitute another year/company/unit.
5. Validate complete candidate-score coverage, unique known IDs, finite five-level scores and bounded confidence. Only intact source rows can support numerical answers.
6. Return exact evidence with source citations; real scorer selection and failed/malformed fake scoring return provider_unavailable without a hidden fallback.
7. Evaluation checks exact numerical fields and document IDs across all three variants.

Measured fixture matches: fixed: 4/16, table: 16/16, table_fake_rerank: 16/16. The primary reported 16/16 result is for table_fake_rerank, not every variant.

Data flow: validated input -> bounded deterministic workflow -> evidence/decision checks -> structured JSON. Source text is data and has no execution or tool authority. Synthetic examples are fictional and reproducible; no Academy documents or datasets are bundled. `data/` contains original fixtures and independently specified expected outcomes. No live model is used to produce the saved measurements.

## Demonstrated results

- Implementation-baseline automated tests: **12 run, 0 failures, 0 errors, 0 skips**.
- Evaluation: **16/16 original synthetic cases matched expected outcomes**.
- Guarded run: source files unchanged; zero network, child-process, outside-write or secret-file events.
- Interpreter: `3.11.9`. Exact corpus/dataset hashes, outcomes and backend labels are in [validation/results.json](validation/results.json); individual test names are in [validation/tests.log](validation/tests.log).

These are mechanical and fixture-level results for the named offline backend, not measured live AI accuracy, a security guarantee or a production reliability estimate. Test-case facts/versions/citations or decision outcomes are asserted; a nonempty answer alone is not a passing evaluation.

## Dependencies, safety and limitations

This MVP ingests original structured CSV tables, not arbitrary PDF/HTML filings. Table-aware boundaries are deterministic structure boundaries, NOT learned semantic chunking. Fixed twelve-word windows deliberately stress row splitting; the resulting gap is constructed fixture behavior, not a fair estimate of production chunking quality. Retrieval is lexical. The scorer is an original deterministic fixture stub: offline_pair_stub for the CrossEncoder edition and offline_rubric_stub for the Jev edition. Neither real model/service has run; no reranking-quality improvement, RAGAS metric, semantic faithfulness or latency advantage is claimed. Fake scores/confidence are not calibrated measurements. The two isolated workspaces vendor the same independently authored evidence kernel and original corpus for a controlled comparison. Real cached CrossEncoder/FlashRank models and compatible tokenizer/embedding packages require approved setup; real TypeSafe/Jev requires verified SDK/auth/timeout contracts and TYPESAFE_API_KEY, with explicit data-disclosure consent. Pinecone/OpenAI/SEC downloading, arithmetic/growth synthesis and model evaluation remain unimplemented. No namespaces or external data are deleted.

`.env.example` lists empty future configuration names. The offline app does not load `.env` or read credentials. `.gitignore` excludes private configuration, caches and generated local databases. The `NOT_READY_FOR_PUBLICATION` file is retained as an owner publication hold. An honestly labeled offline MVP can be published after [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) review; this does not complete the broader real-model integration plan. There is no supported live mode that silently falls back to fixtures.

## Attribution

See [PROJECT_BRIEF.md](PROJECT_BRIEF.md) and [REFERENCE_PROVENANCE.md](REFERENCE_PROVENANCE.md) for The Gen Academy reference and exact inspected revision. The reference was studied read-only for architectural context. Application code, tests and synthetic data here were independently developed; no Academy source, datasets, diagrams or saved outputs were copied. Public reference access is not a reuse license.

## Release verification and demonstration

Run the same application checks configured in GitHub Actions:

```powershell
python -I -S -B tools/release_scan.py
python -I -S -B tools/offline_check.py
```

The first command scans current publishable files and every reachable Git blob for credential patterns, private/generated paths and unsafe file modes. Findings expose paths/rule names, never secret values. It is a bounded custom scan, not gitleaks or a guarantee of secret absence.

The second command runs the implementation tests plus release-safety tests, the labeled fixture evaluation, and the README demo under Python process guards. It denies network/child execution and limits test writes to disposable storage. Its generated `artifacts/` output is ignored. Fresh local evidence is in [validation/release_results.json](validation/release_results.json); the actual synthetic demo output is in [examples/demo-output.json](examples/demo-output.json). Historical implementation evidence remains unchanged in `validation/results.json`.

GitHub Actions is configured for Python 3.11 on Ubuntu and Windows, with read-only repository permissions, no application secrets, full history scanning and immutable action SHAs. Actions checkout/Python provisioning uses GitHub infrastructure; the guarded application tests themselves need no provider/network access. Hosted jobs have **not run** and no passing CI badge is claimed. Windows/Python 3.11 is the locally verified environment; Linux compatibility awaits the first hosted run.

## License, data and authorship

[LICENSE](LICENSE) prepares an MIT license for the independently developed code, tests, synthetic fixtures and documentation. Review this choice before first publication. It grants no rights over external Academy repositories or future third-party models/data. [AUTHORS.md](AUTHORS.md) records AI-assisted development and shared original portfolio code; [DATA_PROVENANCE.md](DATA_PROVENANCE.md) identifies the synthetic inputs and their hashes. No third-party package/model code or real customer dataset is bundled. Future dependencies/models need their own license review.
