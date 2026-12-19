# Financial RAG Pipeline — JEV Variant
**AI Engineering Portfolio | Advanced RAG Pipeline**

A variant of the financial document retrieval pipeline integrated with the **JEV (Joint Enterprise Vendor)** scoring framework. Same table-aware chunking and exact-figure extraction as the cross-encoder version, but uses JEV's scoring methodology for candidate reranking.

---

## Architecture

```
Financial Query
      │
      ▼
  [Query Parser]          ← extract: issuer, metric, fiscal year
      │
      ▼
  [Corpus Loader]         ← CSV-based financial filings
      │
      ▼
  [Table-Aware Chunker]   ← preserves table row boundaries
      │
      ▼
  [BM25 Retriever]        ← initial candidate retrieval
      │
      ▼
  [JEV Scorer]            ← vendor-specific relevance scoring
      │                      validates against JEV scoring metrics
      │
      ▼
  [Exact Figure           ← numerical extraction with
   Extractor]                scale and currency handling
      │
      ▼
   Answer + Source Citation
```

---

## Cross-Encoder vs JEV Comparison

| Feature | Cross-Encoder Variant | JEV Variant |
|---|---|---|
| Reranking Method | Cross-encoder (query, chunk) pairs | JEV vendor scoring framework |
| Scoring | Neural relevance score | Vendor-specific metric validation |
| Integration | Standalone | JEV ecosystem compatible |

---

## Tech Stack

| Component | Implementation | Purpose |
|---|---|---|
| Data Format | Structured CSV | Financial filings with metadata |
| Chunking | Table-aware windowing | Preserve financial table structure |
| Retrieval | BM25 | Keyword candidate generation |
| Scoring | JEV framework | Vendor-specific reranking |
| Extraction | Rule-based parser | Exact figures with scale/currency |

---

## Setup & Usage

```bash
python -B financial_rag.py ask "What was Apple's revenue in FY2024?"
python -B financial_rag.py evaluate
python -B -m unittest discover -s tests -v
```
