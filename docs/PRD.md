# Product Requirements Document

## Member Health Report Generator

- **Status:** Draft v0.1
- **Last updated:** 2026-08-23
- **Primary language:** English
- **Translation:** [`PRD.zh-TW.md`](./PRD.zh-TW.md)

## 1. Document policy

This English file is the main product document. The Traditional Chinese file is a translation for review and communication.

The two files must stay separate. Do not mix full English and Chinese sections in the same file. When the product requirements change, both files should be updated in the same pull request.

The English in this document should stay clear and direct. The target level is about CEFR B2. Short sentences are preferred when they improve clarity.

## 2. Product summary

The Member Health Report Generator creates a client presentation from data stored in Google Sheets.

The system reads approved worksheet ranges, checks and transforms the values, creates charts, writes short business analysis, and places the results into a presentation template.

Google Sheets is the required source of data. The final presentation does not need to be Google Slides. The first delivery format may be PPTX, but the design should allow other output formats later.

Charts may be inserted as high-resolution PNG or SVG files. They do not need to be native editable chart objects in the final presentation.

## 3. Problem statement

The current work has several manual steps:

1. Data is prepared in Google Sheets.
2. Tables and charts are checked or created.
3. Charts are copied into a presentation template.
4. Analysis text is written for the client.
5. The final deck is reviewed for data and layout errors.

Earlier tests tried to copy existing Google Sheets chart objects into Google Slides. This approach created several problems:

- Existing charts can use many separate data ranges and complex settings.
- Some charts cannot be exported in a stable way.
- Google chart IDs and slide object IDs can change when files are copied.
- Browser automation is not reliable for production work in Sheets and Slides.
- Google account, permission, and file format issues add setup work.
- The result is difficult to repeat and maintain.

The product should avoid these problems. It should read final values from fixed Google Sheets ranges and draw new charts from those values. It should not depend on existing chart objects, chart IDs, or browser clicks.

## 4. Product goals

The product should:

1. Read report data from approved Google Sheets ranges.
2. Keep data calculations and chart rules repeatable.
3. Create clear, high-resolution charts from the values.
4. Generate short analysis text only from checked metrics.
5. Use an existing presentation template and brand rules.
6. Produce a presentation that a reviewer can check before client use.
7. Keep client data, credentials, and private files out of the public repository.
8. Make it easy to add more report pages after the P4 test is approved.

## 5. Non-goals for the first version

The first version will not:

- Copy or reverse-engineer existing Google Sheets chart objects.
- Depend on Google Sheets chart IDs or Google Slides object IDs.
- Use browser extensions as the main production method.
- Edit or repair formulas in the source spreadsheet.
- Build a public web application or software-as-a-service product.
- Create native editable charts in Google Slides or PowerPoint.
- Fully automate every report page before the P4 result is approved.
- Store real client data, Google credentials, or confidential templates in GitHub.

## 6. Users

### 6.1 Report operator

The report operator selects the client spreadsheet, report settings, and presentation template. The operator runs the generator and checks the output.

### 6.2 Reviewer

The reviewer compares the result with the source data and the approved design. The reviewer can reject a page when the numbers, analysis, or layout are wrong.

### 6.3 Developer or maintainer

The maintainer updates worksheet mappings, chart rules, themes, and output formats. The maintainer should not need to rewrite the full system when one page changes.

## 7. Main workflow

The expected workflow is:

1. The operator selects a client configuration.
2. The system connects to Google Sheets with read-only access.
3. The system reads the worksheet names and cell ranges defined in the report specification.
4. The system checks that required rows, columns, dates, and numeric values are present.
5. The system transforms the source values into a clean internal data model.
6. The system calculates approved metrics.
7. The chart engine creates PNG or SVG chart assets.
8. The analysis component creates short text from the checked metrics.
9. The presentation renderer places the chart and text into the approved template.
10. The system creates a quality-assurance report.
11. A human reviews the presentation before client delivery.

## 8. Inputs

The system needs the following inputs:

### 8.1 Google Sheets source

- Spreadsheet URL or spreadsheet ID
- Worksheet names
- Fixed cell ranges for each report page
- Read-only Google authentication

### 8.2 Report specification

Each report page needs a separate specification. It should define:

- Page number or page key
- Source worksheet and ranges
- Required fields
- Data filters and date rules
- Metric calculations
- Chart type and series
- Label rules
- Analysis focus
- Text length and font size
- Layout position and size

The specification should use a structured format such as YAML or JSON. Business rules should not be hidden inside long prompts.

### 8.3 Presentation template

The operator provides an approved presentation template. The template may be a PPTX file in the first version.

### 8.4 Theme settings

The theme should include:

- Main font
- Fallback font
- Brand colors
- Extra chart colors
- Text colors
- Font sizes
- Line, grid, and background rules

## 9. Outputs

A successful run should produce:

1. A final presentation file.
2. High-resolution PNG or SVG chart files.
3. A machine-readable metrics file, such as JSON.
4. A quality-assurance report with warnings and errors.
5. A run log that does not contain credentials or sensitive client data.

The final presentation format for the MVP is still an open decision. PPTX is the current recommended option because it avoids browser control and can use the existing template workflow.

## 10. Functional requirements

### FR-1: Read data from Google Sheets

The system must read values from Google Sheets through an API or another stable Google-supported method.

Access should be read-only. The system must not change the source workbook during normal report generation.

### FR-2: Use fixed, reviewable mappings

Each report page must use approved worksheet names and cell ranges. The mapping must be stored in version control.

The system must not use existing chart titles, chart IDs, or slide object IDs as the main source mapping.

### FR-3: Validate source data

Before creating a chart, the system must check:

- Required worksheets exist.
- Required ranges can be read.
- Expected columns are present.
- Date values can be understood.
- Required numeric values are valid.
- Missing or invalid values follow an approved rule.

The run must stop or show a clear warning when a serious data problem is found.

### FR-4: Use repeatable calculations

Metric calculations must be implemented in code or structured configuration. The same input should produce the same metric values.

The system should use final values from Google Sheets unless a metric is clearly defined as a calculation in the generator.

### FR-5: Create charts from values

The system must draw new charts from the approved values. It must not export or copy the old Google Sheets chart object.

Charts must support:

- High-resolution PNG output
- SVG output when the selected presentation format supports it well
- Brand fonts and colors
- Clear legends and axes
- Rules for showing or hiding data labels
- Protection against label overlap where possible

### FR-6: Generate analysis text from checked metrics

The analysis component may use a language model, but it must receive structured and checked metrics.

The text must:

- Use only supported facts from the current report data.
- Follow the page focus.
- Follow the approved length and tone.
- Avoid unsupported causes, predictions, or recommendations.
- Be easy for a human reviewer to edit.

### FR-7: Render into a template

The renderer must keep approved template elements that are outside the report content area.

For each managed page, it must place new chart assets and text in known positions. It should replace only the managed content, not unrelated shapes or pages.

### FR-8: Create a quality-assurance result

The system must check at least:

- All required pages were created.
- Source ranges were read successfully.
- Chart files exist and have valid dimensions.
- Required text is present.
- Fonts and colors follow the theme where they are controlled by the generator.
- No chart or text box is outside the slide area.
- No serious warning is hidden.

### FR-9: Protect private information

The public repository must not contain:

- Google API credentials
- OAuth tokens
- Service-account keys
- Real client spreadsheets
- Real client names or confidential data
- Confidential company templates without approval

Example files must use fake or anonymized data.

### FR-10: Support human review

The first versions must support a human approval step. The system must not send a final deck to a client automatically.

## 11. P4 golden test

P4 is the first end-to-end test. It should prove that the architecture works before other pages are added.

### 11.1 Source

- Worksheet: `【會員健檢】全會員`
- Range 1: `A3:W57`
- Range 2: `B59:F112`

### 11.2 Page purpose

The page explains the brand's overall revenue trend.

### 11.3 Chart requirements

The page uses a combo chart:

- Bars: total member count by month
- Line 1: total revenue by month
- Line 2: online revenue by month
- Line 3: offline revenue by month

Online and offline revenue value labels should be hidden because the chart has many values. The total revenue labels may be shown when they remain readable. Chart text should use about 10-point type. The chart title may be larger when the layout allows it.

### 11.4 Analysis requirements

The page needs about three lines of yearly revenue trend analysis. The body text should use 28-point type.

The analysis must discuss revenue trends only. It should not add unrelated member or funnel analysis.

### 11.5 Font and color requirements

Preferred font:

- Noto Sans
- Fallback: Microsoft JhengHei

Main colors:

- `#000000`
- `#FFFFFF`
- `#9FA0A0`
- `#EFD251`

Support colors:

- `#434343`
- `#1155CC`
- `#008D9C`
- `#EB0202`

A chart should normally use no more than three main data colors, not counting neutral black, white, or gray.

### 11.6 P4 acceptance criteria

P4 is accepted when:

1. The system reads both approved ranges directly from Google Sheets.
2. The chart uses the correct monthly member and revenue series.
3. The values can be checked against the source cells.
4. The chart uses the approved font and color rules.
5. Online and offline revenue labels are hidden.
6. Important labels do not overlap in a way that blocks reading.
7. The analysis is about three lines, uses 28-point type, and discusses only revenue trends.
8. The page fits the approved template without covering protected elements.
9. The final presentation opens correctly.
10. The run creates a clear QA result.

## 12. Proposed product structure

The proposed system has five parts:

1. **Google Sheets connector** — reads approved ranges.
2. **Data and metric layer** — validates and transforms values.
3. **Chart engine** — creates PNG or SVG charts.
4. **Analysis engine** — writes short text from checked metrics.
5. **Presentation renderer** — places assets into the template.

A Python implementation is the current recommendation. Possible libraries include the Google Sheets API client, pandas, matplotlib, and python-pptx. The final library choices should be confirmed during the P4 technical design.

## 13. Milestones

### M0: PRD review

- Review this document.
- Confirm open decisions.
- Approve the P4 scope.

### M1: P4 data pipeline

- Connect to Google Sheets.
- Read the two P4 ranges.
- Validate and transform the data.
- Produce a checked metrics file.

### M2: P4 chart and presentation

- Create the combo chart.
- Add the analysis text.
- Render P4 in the approved template.
- Produce the QA report.

### M3: Page specification framework

- Define a standard YAML or JSON format.
- Add one page at a time after review.
- Keep each page's source, chart, text, and layout rules separate.

### M4: Full report

- Add the remaining approved report pages.
- Run full-deck visual and data QA.
- Document the operator workflow.

### M5: Optional integrations

Possible later work includes:

- Google Slides output
- Google Drive upload
- Gemini, GPT, or another agent interface
- A command-line tool for colleagues
- A simple internal user interface

These are not required for the P4 MVP.

## 14. Risks and controls

### Risk: Google Sheets layout changes

A worksheet, range, or column may change.

**Control:** Validate names and schemas before report generation. Keep mappings in version control.

### Risk: Wrong values are used

A range may contain formulas, formatted text, missing data, or an incomplete month.

**Control:** Define whether each field uses raw values or displayed values. Add data checks and a visible QA report.

### Risk: Charts become hard to read

Long time series can create crowded labels.

**Control:** Use clear label rules, reduce label density, and review chart images before final rendering.

### Risk: The language model adds unsupported claims

Generated text may explain causes that are not in the data.

**Control:** Give the model only checked metrics and strict writing rules. Require human review.

### Risk: Client data enters the public repository

Real files may be committed by mistake.

**Control:** Use `.gitignore`, sample data, secret scanning, and a clear data-handling guide.

### Risk: Fonts differ across computers

The preferred font may not be installed.

**Control:** Check fonts before rendering and use the approved fallback. Do not commit font files to the repository.

## 15. Open decisions for review

The following points are not final yet:

1. **MVP presentation format:** Is PPTX approved as the first output format?
2. **Template:** Which template file is the approved P4 reference, and how will it be provided without publishing confidential content?
3. **Google authentication:** Should local users use OAuth, or should an internal service account be used?
4. **Value type:** Should the system read raw numeric values, displayed values, or both for validation?
5. **Reporting period:** How should the system find the last complete month?
6. **Missing data:** Should missing values stop the run, create blanks, or show a warning?
7. **Narrative review:** Must the analysis always be approved by a human before the final deck is saved?
8. **Chart format:** Should the MVP use PNG for maximum compatibility, SVG for sharp scaling, or both?
9. **Remaining pages:** What are the approved ranges and rules for the other report pages?
10. **File naming:** What client, date, and version format should be used for output files?

## 16. Definition of MVP success

The MVP is successful when a reviewer can provide an approved Google Sheet and template, run the P4 pipeline, and receive a correct P4 presentation page plus chart assets, checked metrics, and a QA result without copying charts by hand or controlling Google Slides through browser clicks.
