# Financial Automation Lab

**Evidence-driven accounts receivable automation | Python · SQLite · Financial controls**

An independent, AI-assisted research and engineering project investigating how financial operations can be automated without sacrificing transaction integrity, traceability or human oversight. The prototype reconciles bank movements, payment instructions and invoice evidence, proposes allocations and routes unresolved cases for review. It does not post accounting entries or move money.

## Executive summary

Two complementary experiments evaluated automation coverage and control effectiveness on controlled datasets.

| Experiment | Outcome | Important qualification |
|---|---|---|
| Allocation engine | 22,532 proposals / 30,000 transactions (75.11% coverage) | 0 preventable incorrect proposals; 30 hidden incorrect allocations remained |
| Recurring receivables | 20,772 drafts / 36,000 transactions (57.70% coverage) | No incorrect drafts observed in recorded simulation; all 35 pattern permissions assumed granted |
| Review workload proxy | 36.49% fewer unresolved records | Not measured human time or actual cost savings |

These are separate experiments with different tasks and synthetic data distributions. Their counts must not be added or interpreted as real-world error rates.

## Architecture

```mermaid
flowchart TD
    A[Bank transactions] --> D[Normalize and match evidence]
    B[Invoices and customer records] --> D
    C[Payment instructions and secondary evidence] --> D
    D --> E[Deterministic validation]
    E --> F{Evidence and controls satisfied?}
    F -->|Yes| G[Draft allocation]
    F -->|No| H[Hold or human review]
    G --> I[Audit and reconciliation]
    H --> I
```

The allocation engine checks invoice uniqueness, competing allocations, partial and combined payments, refund linkage, bank fees and foreign-exchange rounding. Python Decimal and SQLite integer arithmetic provide separate calculation paths over shared parsed inputs, not independent source verification.

## Experiment 1 — Allocation engine

Four versions were compared against the same three frozen final datasets of 10,000 synthetic transactions each (standard, shifted and composite distributions).

| Version | Proposals | Preventable errors | Hidden errors | Unnecessary reviews |
|---|---:|---:|---:|---:|
| v1 | 3,911 | 682 | 6 | 19,303 |
| v2 | 18,178 | 1,169 | 21 | 5,523 |
| v3 | 20,759 | 1,169 | 30 | 2,942 |
| v4 | 22,532 | 0 | 30 | 0 |

The final engine left 7,468 transactions for review. Thirty economically incorrect allocations remained when visible documents shared the same incorrect customer information. Their gross bank value was TRY 306,244.35, not a realized loss. This illustrates a source-integrity limitation that additional arithmetic checks cannot resolve.

## Experiment 2 — Recurring receivables

A 12,000-record development set was followed by three simulated future periods of 12,000 records each. Explicit, revocable pattern permissions were scoped to company and account. Every new transaction was revalidated.

| Measure | Baseline | First 29 permissions | All 35 permissions |
|---|---:|---:|---:|
| Drafts | 12,021 | 17,636 | 20,772 |
| Unresolved records | 23,979 | 18,364 | 15,228 |

The final configuration proposed 90.64% of the 22,917 eligible transactions. Of the unresolved cases, 2,145 were eligible but missed and 13,083 were expected to stop. The desired threshold of at most 10% unresolved records was not met. This experiment used synthetic scenarios and adapted public-data inputs, not live bank or ERP ledgers.

## Run the published allocation engine

Requires Python 3.10+ and its standard library. No API credentials or external services are needed.

```bash
git clone https://github.com/goktugrecepakkus/financial-automation-lab.git
cd financial-automation-lab
python experiments/allocation-benchmark/engine/v4.py < examples/synthetic_payment.json
python experiments/allocation-benchmark/test_engine.py
```

The example contains two synthetic bank movements. Only the one supported by matching invoice and payment evidence should produce a proposal. All monetary amounts are expressed in minor currency units. Missing output for a transaction means review is required.

## Publication and verification status

This initial release contains the original v4 allocation engine and SQL verification logic, a small synthetic example, and a direct-call regression harness adapted from the 19 original cases. The full local research archive additionally contains earlier engine versions, frozen datasets, recurring-receivables code and archived experiment outputs; those components are not yet included in this repository. The numerical research results are historical recorded results, not a new end-to-end run of the published subset.

## Limitations and next steps

**Research prototype — not production-ready.** The runtime is deterministic: AI-assisted development does not imply an LLM-powered production engine. No OCR, live accounting integration, independent sender authentication, measured human time, production reliability or realized fraud losses were established. Future work requires masked real financial records, independent validation, authorization controls and measured operating costs before live integration.

External data references: [Olist public ecommerce dataset](https://github.com/olist/work-at-olist-data/tree/d9e49802f3e92d09ee94ab9ccc5e457f207a8959/datasets) and [BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data) (CC BY 4.0; adapted examples used in the original experiment).

**Portfolio owner:** Göktuğ Recep Akkuş | Economics graduate | Financial analytics and AI-assisted automation. Developed with AI assistance; experimental results and limitations are reported transparently.
