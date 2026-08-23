# Product Requirements Document

## Member Health Report Generator

- **Status:** Draft v0.2
- **Last updated:** 2026-08-24
- **Primary language:** English
- **Translation:** [`PRD.zh-TW.md`](./PRD.zh-TW.md)
- **Data contract:** [`DATA_CONTRACT.md`](./DATA_CONTRACT.md)
- **MVP tracker:** [#6](https://github.com/ting-hong-shieh/member-health-report-generator/issues/6)

## 1. Document policy

This English file is the main product document. The Traditional Chinese file is a translation for review and communication.

The two languages must stay in separate files. When a requirement changes, both files should be updated in the same pull request.

The English should stay clear and direct. The target level is about CEFR B2. Detailed worksheet and field mappings belong in the data contract, not in long prompts.

## 2. Product summary

The Member Health Report Generator creates a client presentation from data stored in Google Sheets.

The system reads approved data, checks the reporting month, calculates metrics, creates charts, writes short business analysis, and places the results into an approved PPTX template.

Google Sheets is the required data source. The MVP output is PPTX. Charts are inserted as high-resolution PNG images. They do not need to be native editable chart objects.

The first end-to-end target is slide P4, the revenue overview page. The other managed pages will be added only after P4 is approved.

## 3. Confirmed MVP decisions

1. Google Sheets is the required data source.
2. The MVP uses read-only OAuth.
3. The MVP output is PPTX.
4. Charts are high-resolution PNG images.
5. The approved PPTX template is stored outside the public repository in Google Drive.
6. The template is read-only. Each run creates a new output file.
7. One presentation must use one reporting month, called `as_of_month`.
8. When the user does not provide a month, the system uses the latest valid month in column E of `【執行】原始自動化報表`.
9. The user may request another valid historical month.
10. Every required page must support the selected month. Otherwise, the run stops.
11. A metric is total by default. Online or offline values are used only when the page rule says so.
12. Existing Google Sheets charts are design references only. They are not a source of truth.
13. The output file name is `客戶名_會員健檢簡報.pptx`.
14. English is the primary documentation language. Traditional Chinese translations stay in separate files.

## 4. Problem statement

The current report process has several manual steps:

1. Prepare or refresh data in Google Sheets.
2. Check tables and chart values.
3. Copy charts into a presentation template.
4. Write short analysis for the client.
5. Review the final deck for data and layout problems.

Earlier tests tried to copy existing Google Sheets chart objects into Google Slides. This created several problems:

- Existing charts use complex and sometimes inconsistent source ranges.
- Some chart objects cannot be exported in a stable way.
- Chart IDs and slide object IDs can change when files are copied.
- Browser control is not reliable for production work in Sheets and Slides.
- Account, permission, and file-format problems add setup work.
- A report can silently mix pages from different months.
- Existing chart definitions may contain wrong or shifted ranges.

The product should avoid these risks. It should read values from Google Sheets, apply explicit business rules, draw new charts, and create a new PPTX file without browser automation.

## 5. Product goals

The product should:

1. Read approved report data from Google Sheets.
2. Use one reporting month across the whole deck.
3. Detect stale, missing, shifted, or invalid data before rendering.
4. Keep metric calculations repeatable.
5. Create clear charts that follow the approved brand style.
6. Generate short analysis from checked metrics only.
7. Preserve protected parts of the presentation template.
8. Create a QA result that a non-developer can review.
9. Keep credentials, client data, private templates, and font files out of the public repository.
10. Make new report pages easy to add after the P4 golden test is approved.

## 6. Non-goals for the MVP

The MVP will not:

- copy or reverse-engineer existing Google Sheets chart objects
- depend on chart IDs or PowerPoint shape IDs as the only locator
- use browser extensions, browser coordinates, or Google Slides as the main production path
- edit or repair formulas in the source spreadsheet
- build a public web application or SaaS product
- create native editable charts in PowerPoint or Google Slides
- automate all nine managed pages before P4 is approved
- send a presentation directly to a client
- store real client files, OAuth tokens, credentials, private templates, or font files in GitHub

## 7. Users

### 7.1 Report operator

The operator selects the spreadsheet, client name, template, and optional reporting month. The operator runs the generator and checks the result.

### 7.2 Reviewer

The reviewer checks the source values, reporting month, analysis, chart readability, and final layout.

The system does not require a separate approval step before saving the PPTX. However, a human remains responsible for final client delivery.

### 7.3 Maintainer

The maintainer updates worksheet mappings, page rules, chart themes, and layout settings. A change to one page should not require a rewrite of the whole system.

## 8. Main workflow

1. The operator provides a client name and Google Sheet.
2. The operator may provide `as_of_month`. If it is missing, the system finds the default month.
3. The system connects to Google Sheets with read-only OAuth.
4. The system reads calculation values and display values.
5. The system checks page readiness for one common month.
6. The system stops on a required-data error.
7. The system transforms the source data into typed internal models.
8. The system calculates approved metrics.
9. The chart engine creates PNG files.
10. The analysis engine writes short text from checked metrics.
11. The system downloads the approved PPTX template from Google Drive.
12. The presentation renderer creates a new PPTX and updates managed content only.
13. The QA layer renders and checks the output.
14. The operator reviews the final presentation.

## 9. Functional requirements

### FR-1: Read Google Sheets through a stable API

The system must use a Google-supported API with read-only OAuth. Normal report generation must not change the source spreadsheet.

### FR-2: Read calculation and display values separately

The system must use unformatted values for calculations, joins, charts, and numeric QA.

The system may use formatted values for display text, table output, and human-readable QA.

A formatted currency or percentage string must not be the only source for a calculation.

### FR-3: Enforce one reporting month

The system must define one `as_of_month` for the whole presentation.

Before rendering, the system must create a page-readiness result. Every required page must support the selected month.

Missing required data for the selected month is an error. Optional missing information may be a warning.

### FR-4: Use clear period keys

The canonical period key is `(year, month)` or an equivalent date value.

Mapping strings may be used to check the segment and row. The system must not assume that every month in a Mapping string has two digits.

Different source blocks must be joined by period keys, not by worksheet row number.

### FR-5: Use explicit metric meaning

Metrics are total metrics unless the page specification explicitly says online or offline.

For example:

- `revenue` means total revenue.
- `buyers` means total buyers.
- `purchase_rate` means total buyers divided by the approved member base.
- `online_revenue` and `offline_revenue` are separate named metrics.

The data contract must define the exact field source for each metric.

### FR-6: Validate source data

Before chart creation, the system must check:

- required worksheets exist
- expected headers and fields exist
- periods are valid and unique within a segment
- required values are numeric
- source blocks do not shift by one or more months
- all required pages support `as_of_month`
- the template matches the expected managed-slide structure

The error report must explain what failed and where.

### FR-7: Create charts from values

The chart engine must draw new charts from approved values. It must not export or copy an old Google Sheets chart object.

Charts must support:

- high-resolution PNG output
- approved fonts and fallback reporting
- approved brand and support colors
- readable legends and axes
- page-specific data-label rules
- reduced label density when labels would overlap
- stable output for the same input

### FR-8: Generate analysis from checked metrics

The analysis component may use a language model, deterministic rules, or a hybrid method.

It must receive structured, checked metrics. It must not read an image and guess the values.

The text must:

- use only facts supported by the current report data
- follow the page focus
- follow the required length and tone
- avoid unsupported causes or predictions
- avoid changing total metrics into online or offline metrics

### FR-9: Render into an external PPTX template

The approved template is stored in Google Drive and is not committed to the public repository.

The system must download it by a configured file reference, treat it as read-only, and create a new PPTX.

The renderer must use the slide number, expected title, layout configuration, and preflight checks. It must not depend only on internal PowerPoint shape IDs.

The renderer must preserve protected template elements such as headers, navigation tabs, logos, footers, and unrelated content.

### FR-10: Create a QA result

The QA result must include:

- selected `as_of_month`
- page-readiness status
- source records or ranges used
- calculation errors and warnings
- chart files and dimensions
- font status
- slide-bound and protected-area checks
- output file path

The result must be readable by a non-developer.

### FR-11: Protect private information

The public repository must not contain:

- OAuth client secrets or tokens
- service-account keys
- real client spreadsheets or confidential data
- the private PPTX template
- font files

Tests must use fake or anonymized fixtures.

## 10. Managed page inventory

The full report currently has nine managed pages:

| Page | Topic | MVP status |
|---|---|---|
| P4 | Revenue overview | First golden test |
| P5 | First-time vs existing customer revenue and buyer trends | After P4 approval |
| P6 | First-time vs existing customer revenue share | After P4 approval |
| P7 | Current-month registrants vs earlier non-buyers | After P4 approval |
| P9 | Existing-customer overview | After P4 approval |
| P10 | Transaction-frequency distribution | After P4 approval |
| P16 | Existing-customer NASLD trends | After P4 approval |
| P20 | Transaction-frequency table | After P4 approval |
| P21 | Transaction-amount table | After P4 approval |

Pages without an approved mapping must not be changed. Pages marked to ignore in the template must not be changed.

## 11. P4 golden test

### 11.1 Page purpose

P4 explains the brand's overall revenue trend.

### 11.2 Required series

- Bars: total member count by month
- Line 1: total revenue by month
- Line 2: online revenue by month
- Line 3: offline revenue by month

### 11.3 Chart rules

- Use a bar-and-line combo chart.
- Hide online and offline revenue value labels.
- Show total revenue labels only when they stay readable.
- Use about 10-point text inside the chart.
- Use Noto Sans when available.
- Use Microsoft JhengHei as the approved fallback.
- Use the approved brand palette.
- Use no more than three main data colors, not counting neutral black, white, or gray.

### 11.4 Analysis rules

- Write about three lines of revenue-trend analysis.
- Use 28-point body text in the presentation.
- Discuss revenue trends only.
- Use checked metrics only.
- Do not add unrelated funnel or member analysis.

### 11.5 Template rules

- Manage slide 4 only during the P4 MVP.
- Keep the title `營收趨勢總覽`.
- Keep the header line, navigation tabs, note, footer, and unrelated shapes.
- Replace the old analysis text.
- Insert the new chart in the approved chart area.
- Fail safely when the slide title or layout preflight does not match.

### 11.6 P4 acceptance criteria

P4 is accepted when:

1. The values come from Google Sheets through read-only OAuth.
2. All series use the same period keys.
3. Total, online, and offline revenue are not confused.
4. The selected `as_of_month` is supported.
5. The chart follows font, color, and label rules.
6. Important labels do not block reading.
7. The analysis uses checked metrics and discusses revenue only.
8. Protected template elements are unchanged.
9. The new PPTX opens correctly.
10. The source template is unchanged.
11. The QA result has no blocking error.
12. The same input produces the same metric output.

## 12. Outputs

A successful P4 run should produce:

1. `客戶名_會員健檢簡報.pptx`
2. a high-resolution P4 PNG chart
3. a machine-readable metrics file, such as JSON
4. a page-readiness result
5. a QA report
6. a safe run log without credentials or private raw values

## 13. Delivery plan

### PR 1: Documentation contract

- PRD v0.2
- Data Contract v0.1
- no production code

### PR 2: Foundation and Google access

- Python package and CLI
- secure configuration
- read-only OAuth
- CI and basic tests

### PR 3: Data and metric pipeline

- Google Sheets reader
- `as_of_month`
- readiness gate
- P4 metric model

### PR 4: P4 output and QA

- P4 chart
- analysis text
- PPTX rendering
- golden and presentation checks

Work on the other eight managed pages starts after P4 is approved.

## 14. Main risks and controls

### Risk: Source sheets change

**Control:** Check sheet names, headers, field types, and period uniqueness before rendering.

### Risk: Different pages use different months

**Control:** Use one `as_of_month` and a blocking page-readiness gate.

### Risk: Total and online fields are confused

**Control:** Use explicit metric names and test field mappings.

### Risk: Charts become hard to read

**Control:** Use page-level label rules and image QA.

### Risk: The analysis adds unsupported claims

**Control:** Give the analysis engine checked metrics only and keep strict page rules.

### Risk: Template changes break layout

**Control:** Run a semantic and layout preflight before modifying the copied file.

### Risk: Private data enters GitHub

**Control:** Use `.gitignore`, anonymized fixtures, secret checks, and an external Drive template.

### Risk: The preferred font is missing

**Control:** Check font availability, use the approved fallback, and report it in QA. Font files must not be committed.

## 15. Open decisions after v0.2

1. The final Google Drive file ID and access setup for the approved PPTX template.
2. The exact P4 chart layout coordinates after the first rendered golden test.
3. Whether the P4 narrative uses deterministic rules, an LLM, or a hybrid method.
4. The final field mappings for P7, P9, and P16 after total-metric validation.
5. The full page specifications for P5, P6, P7, P9, P10, P16, P20, and P21.

These items do not block the documentation PR. They will be resolved in later implementation PRs.

## 16. Definition of MVP success

The MVP is successful when an operator can provide an approved Google Sheet, client name, and configured Drive template, then generate a correct P4 PPTX for one reporting month without copying charts by hand, editing Google Slides, or using browser automation.
