# Doc Central Automation: SEC EDGAR Extractor Pipeline

This repository contains a fully automated, local-first Python pipeline for scraping SEC EDGAR financial filings, converting them to PDFs, and extracting structured metadata (such as Document Type, Entity Name, Dates, and File Numbers) into JSONL format using highly optimized Regex pattern matching.

**Key Feature:** This project does **NOT** rely on LLMs or external ML models, ensuring compliance with strict data privacy policies while maintaining high execution speed.

## Features

1. **Automated Scraping (`scraper.py`)**
   - Uses Playwright to navigate dynamic SEC EDGAR search result pages.
   - Automatically downloads HTML filings and renders them as high-quality PDFs.
   - Names the resulting PDFs uniquely based on the filing entity's name.

2. **Regex Metadata Extraction (`extractor/patterns.py` & `extractor.py`)**
   - Uses PyMuPDF (`fitz`) to rapidly extract text from the generated PDFs.
   - Identifies multiple sub-documents (e.g., Balance Sheets, Income Statements, Appraisals) within a single filing.
   - Intelligently skips Table of Contents (TOC) pages and handles "(continued)" page spanning.
   - Extracts keys: `doc-type`, `property-name` (entity), `doc-date`, `pages`, and `loan-number`.

3. **Batch Processing (`generate_jsonl.py`)**
   - Scans the root directory for all PDFs.
   - Runs the extraction pipeline against every document.
   - Outputs structured `.jsonl` files for each document into the `/results` subdirectory.

## Requirements

Ensure you have Python 3.10+ installed.

```bash
# Install core Python dependencies
pip install -r extractor/requirements.txt
pip install playwright

# Install the Playwright browser binaries required for PDF rendering
playwright install chromium
```

## Usage

### 1. Scrape Filings
Run the scraper to download the latest SEC filings as PDFs. The script will automatically dump the PDFs into the root directory of this project.

```bash
python scraper.py
```

### 2. Extract Metadata
Once your PDFs are ready, run the generator script. This will process all PDFs in the root directory and dump the metadata records into the `results/` folder.

```bash
python generate_jsonl.py
```

## Output Structure

The final output is saved as JSON Lines (`.jsonl`), where each line represents a detected sub-document section within the original PDF. 

Example output record:
```json
{
  "doc-type": "Consolidated Balance Sheet",
  "property-name": "HEARTLAND FINANCIAL USA, INC. | 1800 Larimer Street, Suite 1800",
  "doc-date": "September 30, 2023",
  "pages": "6-8",
  "loan-number": "001-15393",
  "source-file": "HEARTLAND FINANCIAL USA, INC..pdf"
}
```

## Adding New Patterns

If the pipeline encounters a new document type or address format it fails to recognize, you can easily extend its capabilities by adding new Regular Expressions to `extractor/patterns.py`. The matching engine is built to gracefully cascade from high-confidence contextual headers down to broad fallback patterns.
