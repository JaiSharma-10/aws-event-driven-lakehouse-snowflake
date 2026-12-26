# Data contract

## Entities

- A **customer** has one or more **cards**. Each card belongs to one customer.
- A **card** has many **transactions**. Each transaction uses one card.
- A **merchant** has many **transactions**. Each transaction happens at one merchant.
- A transaction carries `transaction_id`, `card_id` and `merchant_id`. It does not carry `customer_id`: we look that up through the card, so the two can never disagree. The cost is one extra join.

## Grain and keys

| File | One row is | Natural key |
|---|---|---|
| customers | one version of one customer | `customer_id` |
| cards | one version of one card | `card_id` |
| merchants | one version of one merchant | `merchant_id` |
| transactions (raw) | one version of one transaction | `transaction_id`, not unique in raw |
| transactions (curated) | one transaction | `transaction_id`, unique after dedupe |

Every row carries `source_updated_at`. Transactions also carry `event_time`, set by the source when the customer paid. Ingest time is set once, when the file lands in S3.

All times and dates are in UTC, including the dates in S3 paths.

## Columns

Every column is required. This is the list the Glue job checks each file against.

**transactions**

| Column | Type | Notes |
|---|---|---|
| `transaction_id` | string | Key |
| `card_id` | string | Links to cards |
| `merchant_id` | string | Links to merchants |
| `amount` | decimal(12,2) | Never negative |
| `currency` | string | Always `INR` in this project |
| `event_time` | timestamp | When the customer paid |
| `source_updated_at` | timestamp | When the source wrote this version |

**customers:** `customer_id` string, `name` string, `city` string, `source_updated_at` timestamp

**cards:** `card_id` string, `customer_id` string, `card_type` string (`debit` or `credit`), `source_updated_at` timestamp

**merchants:** `merchant_id` string, `name` string, `category` string, `city` string, `source_updated_at` timestamp

No card numbers are stored, not even fake ones. All names are made up by the generator.

## Dedupe rule

1. **Same transaction:** two rows are the same transaction when they have the same `transaction_id`.
2. **Winner:** the row with the latest `source_updated_at` wins. Job processing time and ingest time are not used, because they can change on a rerun.
3. **Ties:** broken by file name first, then by the row's position in the file.
4. **Corrections:** a changed amount on the same `transaction_id` is a correction, and the version with the latest `source_updated_at` wins.
5. **`event_time` never changes:** if a new version of a transaction has a different `event_time`, it goes to quarantine with the reason `event_time_changed`. Otherwise the payment could be counted on two days.
6. **Downside:** we trust the source's clock to be right, and the source to always send `source_updated_at`.

## Late data

1. **Raw:** partitioned by ingest date, the day the file landed. If a job fails, we reprocess one folder, and old folders never change.
2. **Curated:** partitioned by event date, the day the customer paid, because analysts ask for sales by that day.
3. **Late row, up to 7 days:** the job reads the existing event-date folder, adds the late row, applies the dedupe rule on `transaction_id`, and overwrites the folder. A rerun gives the same row count. Lateness is `ingest_date` minus the event date, never today's date.
4. **More than 7 days late:** the row goes to quarantine with the reason `too_late`. It is never deleted, and can be loaded after a review.
5. **Late corrections:** the same 7-day limit applies. The old amount stays in curated until the correction is reviewed.
6. **Downside:** one late row means rewriting a whole day, and a day's total is short until its quarantined rows are reviewed.

## Schema changes

1. **New column:** the job keeps running and loads the columns it knows. It logs the new column and sends an alert, and someone decides whether to add it to this contract. Raw keeps the full file, so nothing is lost.
2. **Changed type, or a missing or renamed column:** the affected rows go to quarantine with the reason `schema_mismatch`. They are never deleted, and can be loaded after a review.
3. **Where it is decided:** in the Glue job, between raw and curated. Raw must keep every file exactly as it arrived, and Snowflake is too late because analysts could already see the bad data.
4. **Downside:** a new column is missing from curated until it is approved, and earlier days must then be reprocessed from raw.

## File format

1. **Raw:** JSON, one object per line. Every value carries its column name, so new columns are easy to spot, and we can open a file to read it.
2. **Curated:** Parquet, because analysts read it many times and it is typed, small and fast to scan.
3. **Types:** the Glue job converts dates from text and reads `amount` as a decimal, never a float.
4. **Downside:** JSON files are bigger and slower to scan. We accept this because raw is mostly read once.

## S3 layout

```text
raw/<entity>/ingest_date=YYYY-MM-DD/<created time>_<unique id>.json
curated/transactions/event_date=YYYY-MM-DD/<part files>.parquet
curated/<customers|cards|merchants>/<part files>.parquet
quarantine/<entity>/ingest_date=YYYY-MM-DD/<part files>.json
```

Example: `raw/transactions/ingest_date=2026-12-25/20261225T103000_7f3a9c21.json`

1. **Entity folder:** `customers`, `cards`, `merchants` and `transactions` never mix.
2. **File name:** set by the source, unique and never reused, because the dedupe rule uses it as a tie-breaker.
3. **Quarantine:** keeps the original row plus a `reason` column. Partitioned by ingest date, so we can see what failed each day.
4. **Curated:** only transactions are partitioned by event date. Customers, cards and merchants are small, so they are not partitioned.

## Defects

The generator adds these on purpose, each at a rate we can set.

| Defect | Example | What the pipeline does |
|---|---|---|
| Duplicate | T100 arrives twice | Keeps one, using the dedupe rule |
| Late row | Arrives 1–5 days after the event | Accepts it, within the 7-day limit |
| Missing key | No `transaction_id`, `card_id` or `merchant_id` | Quarantine, reason `missing_key` |
| Missing value | Any other required column is empty, such as `amount` or `event_time` | Quarantine, reason `missing_value` |
| Negative amount | `-500` | Quarantine, reason `negative_amount`. The source never sends refunds in this project |
| New column | `device_type` appears partway through | Keeps running, logs it and sends an alert |

**Order:** the Glue job quarantines bad rows first, then dedupes. Otherwise, rows with no `transaction_id` would all look like the same transaction.

**Check after every run:** counting only this run's rows, raw rows = rows kept in curated + quarantined rows + duplicates dropped. If this doesn't add up, the run fails.
