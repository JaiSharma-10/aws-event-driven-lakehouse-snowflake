# Project plan: `aws-event-driven-lakehouse-snowflake`

Portfolio repo 1 from Part F of [INTERVIEW.md](https://github.com/JaiSharma-10/root/blob/main/INTERVIEW.md), changed to build the data first and the infrastructure after it.

**The pipeline:** synthetic card transactions are dropped into S3, and AWS validates and cleans them. Snowflake loads the result and dbt builds the analytics tables. The pipeline is monitored, tested, cheap, and torn down at the end of each session.

**Timeline:** 5 weeks at 8–10 hours a week (about 1.5 hours on weekdays, 3–4 hours at the weekend). The first plan gave this repo 3 weeks; putting the data first adds a week, and 5 is realistic.

**How it's run:**
- Build and code reviews happen in Claude Code (`claude-personal.ps1`).
- Learning, quizzes and mock interviews happen in the claude.ai Project "DE Project".
- Both use the personal account only.

## Ground rules (from F.1)

- Personal GitHub account, public or synthetic data only, no work code or names.
- No secrets in Git: gitleaks, push protection, `.env.example` only.
- Cost guardrails: a $5 AWS budget alarm, Snowflake XS warehouse with 60-second auto-suspend, a resource monitor, and `make down` after every session.
- The README says "Personal learning project". Never imply it ran in production.
- The reviewer never writes the code. It gives ranked issues, the questions a senior engineer would ask, and one hint when you're stuck.
- Finish this repo before starting the next one.

## Weekly plan

| Week | Build | You learn | Done when |
|---|---|---|---|
| **1 – Foundation and data** | Repo, CI and pre-commit; data contract (`docs/architecture.md`); seeded generator with configurable defects; AWS and Snowflake accounts with guardrails; one Terraform bucket, applied then destroyed | Data contracts, test data design, secret and cost hygiene | CI green; generator tests pass; budget alarm confirmed |
| **2 – Event-driven ingestion (AWS)** | Terraform: raw, curated and quarantine buckets (KMS, versioning, lifecycle); least-privilege IAM roles; an EventBridge rule on object creation; a Step Functions state machine with Retry/Catch and a failure path | IAM, event-driven design, infrastructure as code | Uploading a generator file starts the state machine; uploading the **same file twice** doesn't double-process it |
| **3 – Transform (Glue PySpark)** | Glue job: explicit schema, dedupe using your contract's rule, quarantine of bad rows with a reason column, late-data handling, dynamic partition overwrite; local Spark unit tests; Glue Catalog with partition projection; Athena validation queries | Spark: schemas, partitioning, shuffles, small files, idempotent writes | Reconciliation holds: **raw = curated + quarantined + duplicates dropped**; tests run in CI |
| **4 – Snowflake and dbt** | Storage integration and external stage; Snowpipe auto-ingest; one Stream/Task flow; dbt staging → marts (`fct_transactions`, `dim_customer` as SCD2, `dim_merchant`); tests, source freshness, incremental MERGE | Snowpipe vs COPY, Streams/Tasks, incremental models | A new file in S3 appears in the marts with no manual step; dbt tests pass |
| **5 – Ops and finish** | CloudWatch alarms → SNS; `docs/runbook.md`; failure drills (malformed file, replayed file, a batch 3 days late, schema drift); architecture diagram; measured numbers (rows, runtime, cost); `make down`; tag `v1.0` | Alerting, RCA, runbooks, cost | Demo in under 5 minutes; README complete; everything torn down |

## Week 1: daily tasks

| Day | Task | What you learn | Done when |
|---|---|---|---|
| **1** | Personal GitHub: 2FA, secret scanning and push protection on. Create the repo with the F.5 layout: `.gitignore`, MIT `LICENSE`, `.env.example`, README skeleton (F.6) | Secret hygiene from commit 1 | Repo exists; `.gitignore` covers `.env`, `*.tfstate`, `data/` |
| **2** | `pre-commit` (gitleaks, ruff), a `Makefile` (`setup`, `test`), and the CI workflow from F.5. Protect `main`; work only through PRs from now on | CI/CD and engineering standards | Green check on your first PR |
| **3** | **No code. Write `docs/architecture.md`, the data contract:** entities (customers, cards, merchants, transactions); the grain of each file; natural keys; event time vs ingest time; S3 path and partition scheme; file format; the defects you'll inject | Designing before building | You can answer the 4 questions below |
| **4** | Generator v1: seeded and deterministic; writes batches of files to a local `data/` folder in your S3 path layout | Reproducible test data | A pytest proves that the same seed gives byte-identical output |
| **5** | Generator v2: defects at configurable rates (duplicate transaction IDs, events 1–5 days late, null keys, negative amounts, a new column appearing mid-run) | Thinking like the system that has to handle bad data | Tests check that each defect shows up at roughly its configured rate |
| **6** (weekend) | AWS: MFA on the root account, an admin identity (not root), a $5 budget alarm, the region `ap-south-1`, a CLI profile. Snowflake trial: XS warehouse, 60-second auto-suspend, a resource monitor. Terraform: **one** versioned S3 bucket, `apply`, then `destroy` | Cost guardrails; what Terraform state is | Bucket created and destroyed; the budget alarm email is confirmed |
| **7** | Profile README (F.7). Write `docs/retro-week1.md`: 3 things you learned, 1 you're unsure about. Then a quiz on the week | Explaining your choices | Retro committed; quiz done |

**Day 3 questions. Answer them in writing before you build the generator:**

1. If the same transaction arrives twice with different ingest times, which copy wins, and how will a later stage know?
2. A transaction from 3 days ago arrives today. Does it go into the event-date partition or the ingest-date partition? What does each choice cost downstream?
3. A new column appears in the source. Should the pipeline fail, quarantine the record, or pass it through, and where is that decided?
4. Why did you choose JSON, CSV or Parquet for the raw files?

## Review checkpoints (send these to the build session)

- **Week 1:** Day 3 data contract answers, then the generator PR.
- **Week 2:** IAM policies (is every permission needed?) and the state machine's failure path.
- **Week 3:** the Glue job PR, the dedupe and late-data logic, and the reconciliation numbers.
- **Week 4:** the Snowpipe setup, the SCD2 model and the incremental strategy.
- **Week 5:** runbook, drill results, README. Do a final "senior review" of the whole repo before tagging `v1.0`.

## Questions each week prepares you to answer

- **Week 2:** "How do you make an event-driven pipeline idempotent?"
- **Week 3:** "How do you handle late-arriving data and duplicates in Spark?"
- **Week 4:** "Snowpipe vs COPY vs Streams/Tasks: when would you use each?"
- **Week 5:** "Walk me through an incident and how you'd detect it."

## Progress

| Week | Status | Notes |
|---|---|---|
| 1 | in progress (Days 1–4 done) | Day 1 done 2026-12-10 (PR #3): `.gitignore`, `.env.example`, README skeleton with disclaimer; 2FA, secret scanning and push protection on (user confirmed). Day 2 done 2026-12-11 (PR #5, CI green on the PR and on `main`): pinned `requirements-dev.txt`, pre-commit (pre-commit-hooks, gitleaks, ruff), `Makefile` (setup, lint, test), 2 tests in `tests/test_env_example.py`, CI (`pull_request` + push to `main`, `contents: read`), ruleset on `main` (PR required, required check `test`, no force push or deletion). PR #5 was merged before review; merge only after review from now on. Snowflake auth variable in `.env.example` on Day 6. Open Day 2 review questions: gitleaks in both places, effect of pinning, job-level vs top-level `permissions`, whether test 2 should depend on test 1. Day 3 done 2026-12-25 (PR #7, CI green on the PR and on `main`): data contract in `docs/architecture.md`, `python -m` in the Makefile, gitleaks over the full history in CI. PR #7 was also merged before review. Follow-up in the Day 3 progress PR: rules for missing values, late corrections and a changed `event_time`. Revise: why `source_updated_at` survives reprocessing, and why bad rows are quarantined before dedupe. Day 4 done 2026-12-26 (branch `feat/generator-v1`): `data_generator/generate.py` writes customers, merchants, cards and transactions as JSON lines in the contract's raw path; `tests/test_generator.py` proves the same seed gives byte-identical files. Contract currency changed to INR. Next: Day 5 (generator v2, defects) |
| 2 | not started | |
| 3 | not started | |
| 4 | not started | |
| 5 | not started | |

## After `v1.0`

Move on to repo 2, `airflow-batch-backfills`, from Part F (§F.4.1).
