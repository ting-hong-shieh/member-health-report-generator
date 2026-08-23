# Data Contract

## Member Health Report Generator

- **Status:** Draft v0.1
- **Last updated:** 2026-08-24
- **Primary language:** English
- **Translation:** [`DATA_CONTRACT.zh-TW.md`](./DATA_CONTRACT.zh-TW.md)
- **Related PRD:** [`PRD.md`](./PRD.md)

## 1. Purpose

This document defines how the report generator reads, joins, validates, and names data from Google Sheets and the PPTX template.

The PRD defines what the product must do. This data contract defines which data means what and how the program may use it.

The contract is based on the reviewed workbook and presentation template. Future workbook changes must update this contract before production code changes.

## 2. Global rules

### 2.1 One reporting month

One deck must use one `as_of_month`.

The default month is the latest valid date in column E of `【執行】原始自動化報表`.

The user may provide another valid month. Every required page must support that month before rendering starts.

### 2.2 Total metrics by default

A metric is total unless the page specification explicitly says online or offline.

Examples:

- `revenue` means total revenue.
- `buyers` means total buyers.
- `purchase_rate` means total buyers divided by the approved member base.
- `online_revenue` and `offline_revenue` are separate named metrics.

### 2.3 Calculation values and display values

The system reads two value modes:

- **Unformatted values:** used for calculations, joins, charts, and numeric QA.
- **Formatted values:** used for display text, table output, and human-readable QA.

Formatted currency and percentage strings must not be the only input to calculations.

### 2.4 Period keys

The canonical period key is `(year, month)` or an equivalent date value.

Mapping strings may contain a segment name and a month, but month values may be written with or without a leading zero. The program must not parse months by fixed character positions.

When year and month columns exist, they are the primary period source. Mapping strings are used for segment and row validation.

### 2.5 Cross-block alignment

Different worksheet blocks must be aligned by period key. They must not be aligned by row number.

### 2.6 Existing charts are reference-only

Existing Google Sheets and PPTX charts show the expected topic and style. They are not a source of truth for data ranges or values.

The generator draws new charts from approved data values.

## 3. Source hierarchy

### 3.1 Tier 1: Canonical monthly fact table

The preferred monthly source is:

- Worksheet: `【執行】原始自動化報表`

Observed fields in the reviewed workbook:

| Column | Meaning | Internal name |
|---|---|---|
| B | Segment | `segment` |
| C | Year | `year` |
| D | Month | `month` |
| E | Date | `period_date` |
| G | Member or segment count | `member_count` |
| P | Online buyers | `online_buyers` |
| Q | Total buyers | `buyers` |
| T | Online revenue | `online_revenue` |
| U | Total revenue | `revenue` |

When an explicit offline revenue field is not used:

```text
offline_revenue = revenue - online_revenue
```

This source is preferred for P4, P5, and P6 where the reviewed values match the related derived tables.

### 3.2 Tier 2: Page-specific derived tables

Page-specific sheets remain valid sources when a required business field has not yet been mapped safely to the canonical fact table.

Reviewed derived sheets include:

- `【會員健檢】全會員`
- `【會員健檢】新舊客分佈`
- `【會員健檢】首購客`
- `【會員健檢】舊客`

Each logical block must have:

- an expected header signature
- a data start row
- a segment or block name
- year and month fields, when available
- a bounded end rule

A block must not scan through the next header or the next logical table.

### 3.3 Tier 3: RFM tables

RFM pages use explicit table ranges:

- `RFM_F!B7:K20`
- `RFM_M!B9:J23`

These ranges are explicit because blank or total rows make a simple “stop at first blank” rule unsafe.

## 4. Reporting-period readiness

Before metric calculation, the system builds a readiness record for every required page.

Example fields:

```json
{
  "page": "P4",
  "as_of_month": "2026-05",
  "latest_available_month": "2026-05",
  "ready": true,
  "errors": [],
  "warnings": []
}
```

The full run stops when any required page has `ready: false`.

A page may be not ready because:

- its required segment is missing
- the selected month is missing
- required fields are empty or not numeric
- the period is duplicated
- required source blocks end at different months
- the worksheet structure no longer matches the contract

## 5. Error and warning policy

### 5.1 Blocking errors

The run stops for:

- a missing required worksheet
- a missing required field or header
- an invalid or duplicate period
- a required page that cannot support `as_of_month`
- a total metric that is only available as an online metric
- an unexpected template slide or title
- a chart or text object outside the slide area

### 5.2 Non-blocking warnings

The run may continue for:

- font fallback
- a hidden optional label
- a missing optional metric
- a non-blocking visual difference
- a safe zero denominator handled by an approved rule

## 6. Page contracts

## 6.1 P4 — Revenue overview

### Purpose

Show overall member growth and total, online, and offline revenue trends.

### Preferred source

Canonical fact table:

- Worksheet: `【執行】原始自動化報表`
- Segment: `全會員`

### Required fields

- `year`
- `month`
- `member_count`
- `revenue`
- `online_revenue`
- calculated `offline_revenue`

### Validation sources

The reviewed derived sheet has two logical blocks:

1. Revenue block: `【會員健檢】全會員!A3:W57`
   - group header: row 3
   - field header: row 4
   - data starts: row 5
   - total revenue: column F
   - online revenue: column J
   - offline revenue: column Q

2. Member block: `【會員健檢】全會員!B59:F112`
   - field header: row 59
   - data starts: row 60
   - total member count: column F

The two blocks join on `(year, month)`. They must not be read as one table.

### Output

- monthly combo chart
- total member bars
- total, online, and offline revenue lines
- short revenue-trend analysis

## 6.2 P5 — First-time vs existing customers

### Preferred source

Canonical fact table with segments:

- `首購客`
- `舊客`

### Required total metrics

- `member_count`
- `buyers`
- `revenue`

### Reference derived layout

- Worksheet: `【會員健檢】新舊客分佈`
- first-time block: `A:Z`
- existing-customer block: `AB:AZ`
- header row: 1
- data starts: row 2

The two blocks align by `(year, month)`, not by row number.

## 6.3 P6 — First-time vs existing customer revenue share

### Preferred source

Use the same canonical segment data as P5.

### Required metrics

- first-time customer total revenue
- existing-customer total revenue
- combined revenue
- each segment’s revenue share

Revenue share calculations must use total revenue, not online revenue.

## 6.4 P7 — Current-month registrants vs earlier non-buyers

### Source

Worksheet: `【會員健檢】首購客`

Reviewed logical blocks:

| Block | Header row | Data start row |
|---|---:|---:|
| Current-month registrants | 47 | 48 |
| Earlier registrants without first purchase | 91 | 92 |

The blocks align by `(year, month)`.

All general metrics are total metrics. The final field-to-column mapping must be validated before P7 implementation.

## 6.5 P9 — Existing-customer overview

### Source

Worksheet: `【會員健檢】舊客`

Required topics:

- total existing-customer revenue and member-count trend
- total buyer count and purchase-rate trend

All general metrics are total metrics. The final field-to-column mapping must be validated before P9 implementation.

## 6.6 P10 — Transaction-frequency distribution

### Source

Worksheet: `RFM_F`

Use the approved transaction-frequency table fields to create:

- people distribution share
- revenue contribution share

The initial source table is `RFM_F!B7:K20`. Column mapping must use header names, not only fixed column positions.

## 6.7 P16 — Existing-customer NASLD

### Source

Worksheet: `【會員健檢】舊客`

Reviewed blocks:

| Segment | Header row | Data start row |
|---|---:|---:|
| N | 47 | 48 |
| A | 86 | 87 |
| S | 125 | 126 |
| L | 164 | 165 |
| D | 203 | 204 |

Each block must stop before the next logical header. The five segments align by `(year, month)`.

Revenue means total revenue. The final field-to-column mapping must be validated before P16 implementation.

## 6.8 P20 — Transaction-frequency table

### Source

- Worksheet: `RFM_F`
- Range: `B7:K20`

The range includes the approved header, category rows, and the final summary row. The summary row must not be removed only because the key cell is blank.

The renderer creates a presentation table or a high-resolution table image based on the page specification. P4 approval is not blocked by this decision.

## 6.9 P21 — Transaction-amount table

### Source

- Worksheet: `RFM_M`
- Range: `B9:J23`

The range stops before the `TOTAL` row below it. The system must not extend the range to the first blank row.

## 7. Presentation template contract

### 7.1 Template source

The reviewed template is a PPTX file stored outside the public repository. The implementation uses a configured Google Drive file ID.

The source file is read-only. Every run creates a copy in the output path.

### 7.2 Managed pages

The current managed pages are:

- P4
- P5
- P6
- P7
- P9
- P10
- P16
- P20
- P21

All other pages stay unchanged unless a later contract adds them.

### 7.3 Page identification

A page must be identified by:

1. slide number
2. expected page title
3. expected layout or protected elements
4. page-specific configuration

Internal shape IDs must not be the only locator.

### 7.4 P4 template rules

Expected title:

```text
營收趨勢總覽
```

Protected content includes:

- the title
- the top divider line
- the navigation tabs
- the existing note box
- the footer and page number
- unrelated shapes

Managed content includes:

- the old analysis text
- the chart title or chart-area label when required
- the new P4 chart image

The first P4 golden test will confirm the final chart coordinates. A layout preflight must fail before editing when the expected title or protected structure is missing.

### 7.5 Reference-only objects

Existing pictures on P5, P7, P9, P10, and P16 show the intended style and layout. Existing tables on P20 and P21 show the intended table style.

The generator must not use those objects as a data source.

## 8. Internal data models

The implementation should use typed records similar to the following.

### 8.1 Monthly segment record

```text
segment
year
month
period_date
member_count
buyers
online_buyers
revenue
online_revenue
offline_revenue
```

### 8.2 Page readiness record

```text
page
as_of_month
latest_available_month
ready
errors
warnings
```

### 8.3 RFM row

```text
category
people
people_share
transactions
revenue
revenue_share
average_order_value
contribution_per_person
```

Not every source page needs every field. Missing optional fields must be explicit, not guessed.

## 9. Provenance and QA

For each generated page, the QA output should record:

- worksheet and source policy
- segment or block
- period range
- `as_of_month`
- field mapping version
- row count
- missing-value count
- warning and error list
- output asset path

The program should be able to explain which data created each chart or table without exposing confidential raw data in normal logs.

## 10. Change control

A source change requires a data-contract update when it changes:

- worksheet names
- header names
- field meaning
- segment names
- block boundaries
- period rules
- required page months
- template titles or managed regions

Contract changes should be reviewed before production code is changed.
