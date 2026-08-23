# Member Health Report Generator

This project generates slide P4 (`營收趨勢總覽`) of a member health report from
validated Google Sheets values. It reads source data through read-only Google APIs,
creates new chart assets, and writes a new PPTX without changing the Sheet or the
template.

The implementation currently targets the P4 golden test. The remaining managed
slides stay unchanged until P4 is approved.

## Requirements

- Python 3.11 or later
- a Google Cloud OAuth desktop client with the Google Sheets and Drive APIs enabled
- read access to the source spreadsheet and PPTX template

## Install

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
member-health-report --help
```

Copy `.env.example` to `.env` for a local reference, then export the variables in
your shell or pass the matching command-line options. The program does not load
`.env` implicitly, which avoids surprising configuration precedence.

## Google OAuth

1. Enable the Google Sheets API and Google Drive API in a Google Cloud project.
2. Create an OAuth client of type **Desktop app**.
3. Download the client secret JSON outside this repository.
4. Set `MHR_OAUTH_CLIENT_SECRET_PATH` and `MHR_OAUTH_TOKEN_PATH` to local paths.
5. Run `member-health-report auth`. The first run opens Google's consent flow and
   stores the refresh token at the configured token path.

The requested scopes are read-only:

- `https://www.googleapis.com/auth/spreadsheets.readonly`
- `https://www.googleapis.com/auth/drive.readonly`

Do not commit the client secret, token, real workbook, downloaded template, or client
output. Common names for these files are excluded by `.gitignore`.

## Configuration check

```bash
member-health-report check-config \
  --spreadsheet 'https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit' \
  --template-file-id TEMPLATE_FILE_ID \
  --client-name '示例客戶' \
  --output-dir output
```

`check-config` validates identifiers, paths, and the optional `YYYY-MM` reporting
month. It does not contact Google or print private identifier values.

## Generate P4

The private PPTX template must mark exactly two slide-4 objects with stable shape
names: one chart target and one analysis target. Copy
`examples/p4-layout.example.json`, replace its bounds, shape names, and colors with
approved values from the template review, and set `MHR_P4_LAYOUT_PATH` to that local
file. Do not treat the example coordinates or colors as approved production values.

```bash
member-health-report generate-p4
```

The command runs source validation and the single-period readiness gate before it
creates chart or presentation files. A successful run writes `metrics.json`,
`page_readiness.json`, `p4_revenue_overview.png`, `qa_report.json`,
`qa_summary.txt`, `run_log.json`, and `客戶名_會員健檢簡報.pptx` below the configured
output directory. When LibreOffice and Poppler are installed, it also renders every
slide below `qa_rendered_slides/` for local review. Missing render tools produce a
warning; a render failure is blocking. The source template is opened read-only and
the generated presentation is saved as a separate file.

## Development checks

```bash
ruff check .
ruff format --check .
mypy src
pytest --cov=member_health_report --cov-report=term-missing
```

The product requirements and workbook mappings are documented in
[`docs/PRD.md`](docs/PRD.md) and [`docs/DATA_CONTRACT.md`](docs/DATA_CONTRACT.md).
