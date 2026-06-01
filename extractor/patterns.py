import re

# ==============================================================================
# FINANCIAL DOCUMENT METADATA EXTRACTION - REGEX PATTERNS (v3)
# Rebuilt for real-world SEC filings (10-Q, 10-K, NPORT) and real estate docs.
# Handles multi-section PDFs where one file contains many sub-document types.
# ==============================================================================

# ------------------------------------------------------------------------------
# 1. SUB-DOCUMENT / SECTION TYPE IDENTIFICATION
# ------------------------------------------------------------------------------
# Each entry: (normalized_name, compiled_regex)
# Order matters - more specific patterns first to avoid false positives.
# These are designed to match actual section headers in SEC filings.

SECTION_PATTERNS = [
    # --- Financial Statements (SEC Filing Sub-Sections) ---
    ("Consolidated Balance Sheet",
     re.compile(
         r'CONSOLIDATED\s+BALANCE\s+SHEET',
         re.IGNORECASE)),
    ("Consolidated Statements of Operations",
     re.compile(
         r'CONSOLIDATED\s+STATEMENTS?\s+OF\s+OPERATIONS',
         re.IGNORECASE)),
    ("Consolidated Statements of Income",
     re.compile(
         r'CONSOLIDATED\s+STATEMENTS?\s+OF\s+INCOME(?!\s+\(LOSS\)\s+AND\s+COMPREHENSIVE)',
         re.IGNORECASE)),
    ("Consolidated Statements of Comprehensive Income",
     re.compile(
         r'CONSOLIDATED\s+STATEMENTS?\s+OF\s+COMPREHENSIVE\s+(?:INCOME|LOSS)',
         re.IGNORECASE)),
    ("Consolidated Statements of Cash Flows",
     re.compile(
         r'CONSOLIDATED\s+STATEMENTS?\s+OF\s+CASH\s+FLOWS',
         re.IGNORECASE)),
    ("Consolidated Statements of Equity",
     re.compile(
         r'CONSOLIDATED\s+STATEMENTS?\s+OF\s+(?:CHANGES?\s+IN\s+)?(?:EQUITY|STOCKHOLDERS)',
         re.IGNORECASE)),
    ("Consolidated Schedule of Investments",
     re.compile(
         r'CONSOLIDATED\s+SCHEDULE\s+OF\s+INVESTMENTS',
         re.IGNORECASE)),

    # --- Standalone (non-"consolidated") variants ---
    ("Balance Sheet",
     re.compile(
         r'(?<!CONSOLIDATED\s)BALANCE\s+SHEET',
         re.IGNORECASE)),
    ("Income Statement",
     re.compile(
         r'(?:INCOME\s+STATEMENT|PROFIT\s+(?:AND|&)\s+LOSS|STATEMENT\s+OF\s+OPERATIONS)',
         re.IGNORECASE)),
    ("Cash Flow Statement",
     re.compile(
         r'(?:CASH\s*FLOW\s+STATEMENT|STATEMENT\s+OF\s+CASH\s+FLOWS)',
         re.IGNORECASE)),

    # --- SEC Form-Level Document Types ---
    ("SEC Form 10-Q",
     re.compile(
         r'\bFORM\s+10-Q(?:/A)?\b',
         re.IGNORECASE)),
    ("SEC Form 10-K",
     re.compile(
         r'\bFORM\s+10-K(?:/A)?\b',
         re.IGNORECASE)),
    ("NPORT Filing",
     re.compile(
         r'\bNPORT-(?:EX|P)\b',
         re.IGNORECASE)),

    # --- Real Estate Specific ---
    ("Schedule of Real Estate Owned",
     re.compile(
         r'SCHEDULE\s+OF\s+REAL\s+ESTATE\s+(?:OWNED|INVESTMENTS)',
         re.IGNORECASE)),
    ("Real Estate Investments",
     re.compile(
         r'(?:REAL\s+ESTATE\s+INVESTMENTS|PRIVATE\s+REAL\s+ESTATE)',
         re.IGNORECASE)),
    ("Collateralized Mortgage Obligations",
     re.compile(
         r'COLLATERALIZED\s+MORTGAGE\s+OBLIGATIONS',
         re.IGNORECASE)),
    ("Asset-Backed Securities",
     re.compile(
         r'ASSET[- ]BACKED\s+SECURITIES',
         re.IGNORECASE)),
    ("Investments in Real Estate Loans",
     re.compile(
         r'INVESTMENTS?\s+IN\s+REAL\s+ESTATE\s+LOANS',
         re.IGNORECASE)),

    # --- Other Common Financial Docs ---
    ("Appraisal Report",
     re.compile(r'\bAPPRAISAL\s+REPORT\b', re.IGNORECASE)),
    ("Tax Return",
     re.compile(r'\b(?:TAX\s+RETURN|FORM\s+1040|FORM\s+1120)\b', re.IGNORECASE)),
    ("Rent Roll",
     re.compile(r'\bRENT\s+ROLL\b', re.IGNORECASE)),
    ("Bank Statement",
     re.compile(r'\bBANK\s+STATEMENT\b', re.IGNORECASE)),
    ("Closing Disclosure",
     re.compile(r'\b(?:CLOSING\s+DISCLOSURE|HUD-?1|SETTLEMENT\s+STATEMENT)\b', re.IGNORECASE)),
    ("Notes to Financial Statements",
     re.compile(r'\bNOTES?\s+TO\s+(?:CONSOLIDATED\s+)?(?:FINANCIAL\s+STATEMENTS?|SCHEDULE)', re.IGNORECASE)),
    ("Management Discussion and Analysis",
     re.compile(r"MANAGEMENT'?S?\s+DISCUSSION\s+AND\s+ANALYSIS", re.IGNORECASE)),
]

# Pattern to detect "(cont'd)" or "(continued)" lines — used to SKIP them
# so we don't double-count a section that spans multiple pages.
CONTINUATION_PATTERN = re.compile(
    r'\(cont(?:inued|\'d)\)', re.IGNORECASE
)

# Pattern to detect Table of Contents pages
TOC_PAGE_PATTERN = re.compile(
    r'^(?:Table\s+of\s+Contents|INDEX)\s*$', re.IGNORECASE | re.MULTILINE
)

# Pattern to detect TOC-style lines: text followed by a bare page number
# Examples: "Consolidated Balance Sheets ... 2", "Item 1. Financial Statements    5"
TOC_LINE_PATTERN = re.compile(
    r'^.{10,}\s+\d{1,3}\s*$', re.MULTILINE
)

# ------------------------------------------------------------------------------
# 2. FILING ENTITY / PROPERTY NAME EXTRACTION
# ------------------------------------------------------------------------------
# For SEC filings the "property-name" is actually the registrant/entity name.
# We look for the standard SEC cover page pattern.

ENTITY_PATTERNS = [
    # SEC-style: "(Exact name of ...)"
    re.compile(
        r'(?P<entity>.+?)\s*\n\s*\(Exact\s+name\s+of\s+(?:Registrant|issuer)',
        re.IGNORECASE | re.MULTILINE),
    # Fallback: look for prominent company name header on its own line
    re.compile(
        r'^\s*(?P<entity>[A-Z][A-Z\s\.\,\&]{10,}(?:INC|LLC|LP|CORP|TRUST|FUND)\.?)\s*$',
        re.MULTILINE),
]

PROPERTY_ADDRESS_PATTERNS = [
    re.compile(
        r'(?:Property|Subject\s*Property|Property\s*Address|Address)\s*[:\-]\s*(?P<address>.+?)(?=\n|$)',
        re.IGNORECASE),
    re.compile(
        r'(?P<address>\d{1,5}\s+[A-Za-z][A-Za-z0-9\s\,\.\-]{5,50}?'
        r'(?:Street|St|Avenue|Ave|Boulevard|Blvd|Road|Rd|Drive|Dr|Lane|Ln|Court|Ct|Way|Place|Pl)\.?'
        r'(?:\s*,\s*(?:Suite|Ste|Apt|Unit|#)\s*\S+)?'
        r'(?:\s*,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5})?)',
        re.IGNORECASE),
]

# ------------------------------------------------------------------------------
# 3. DATE EXTRACTION
# ------------------------------------------------------------------------------
# Multiple date formats + contextual prefixes specific to SEC filings.

DATE_PREFIXES = (
    r'(?:'
    r'[Dd]ate|[Aa]s\s*of|[Pp]eriod\s*[Ee]nding|[Ss]tatement\s*[Dd]ate'
    r'|[Ff]or\s*(?:the\s*)?(?:quarterly\s*)?(?:period|year|quarter)\s*ended'
    r'|[Dd]ated|[Ff]iled'
    r')\s*[:\-]?\s*'
)

DATE_PATTERNS = [
    # --- With contextual prefix (HIGH confidence) ---
    # "For the quarterly period ended September 30, 2024"
    re.compile(
        f'{DATE_PREFIXES}'
        r'(?P<doc_date>(?:January|February|March|April|May|June|July|August|September|October|November|December)'
        r'\s+\d{1,2},?\s+\d{4})',
        re.IGNORECASE),
    # MM/DD/YYYY
    re.compile(
        f'{DATE_PREFIXES}'
        r'(?P<doc_date>(?:0?[1-9]|1[0-2])[\/\-\.](?:0?[1-9]|[12]\d|3[01])[\/\-\.]\d{2,4})',
        re.IGNORECASE),
    # YYYY-MM-DD
    re.compile(
        f'{DATE_PREFIXES}'
        r'(?P<doc_date>\d{4}[\/\-\.](?:0?[1-9]|1[0-2])[\/\-\.](?:0?[1-9]|[12]\d|3[01]))',
        re.IGNORECASE),

    # --- Without prefix (FALLBACK) ---
    # Full month name
    re.compile(
        r'(?P<doc_date>(?:January|February|March|April|May|June|July|August|September|October|November|December)'
        r'\s+\d{1,2},?\s+\d{4})',
        re.IGNORECASE),
    # Abbreviated month
    re.compile(
        r'(?P<doc_date>(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
        r'\s+\d{1,2},?\s+\d{4})',
        re.IGNORECASE),
    # MM/DD/YYYY
    re.compile(
        r'(?P<doc_date>\b(?:0?[1-9]|1[0-2])[\/\-\.](?:0?[1-9]|[12]\d|3[01])[\/\-\.]\d{4}\b)'),
]

# ------------------------------------------------------------------------------
# 4. LOAN / FILE / COMMISSION NUMBER EXTRACTION
# ------------------------------------------------------------------------------
LOAN_NUMBER_PATTERNS = [
    re.compile(
        r'(?:Commission\s*File\s*Number|File\s*(?:Number|No\.?|#))\s*[:\-]?\s*(?P<loan_number>[A-Z0-9\-\.]{5,20})',
        re.IGNORECASE),
    re.compile(
        r'(?:Loan|Account|Acct)\s*(?:Number|No\.?|#)\s*[:\-]?\s*(?P<loan_number>[A-Z0-9\-\.]{5,20})',
        re.IGNORECASE),
]

# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def extract_field(text, compiled_patterns, group_name=None):
    """Apply a list of compiled regex patterns; return the first match."""
    for pattern in compiled_patterns:
        match = pattern.search(text)
        if match:
            if group_name and group_name in match.groupdict():
                val = match.group(group_name)
                # Normalize whitespace (nbsp, newlines, etc.)
                val = re.sub(r'[\xa0\u00a0]', ' ', val)
                val = re.sub(r'\s+', ' ', val).strip()
                return val
            elif match.groups():
                val = match.group(1)
                val = re.sub(r'[\xa0\u00a0]', ' ', val)
                val = re.sub(r'\s+', ' ', val).strip()
                return val
    return None


def _is_toc_page(page_text):
    """
    Heuristic: a page is a TOC page if it starts with 'Table of Contents' or 'INDEX'
    AND has multiple lines that end with bare page numbers.
    """
    if TOC_PAGE_PATTERN.search(page_text[:200]):
        toc_lines = TOC_LINE_PATTERN.findall(page_text)
        if len(toc_lines) >= 3:
            return True
    return False


def _is_toc_line(text, match_obj):
    """
    Check if a specific regex match falls on a TOC-style line
    (i.e., text ending with a bare page number).
    """
    line_start = text.rfind('\n', 0, match_obj.start()) + 1
    line_end = text.find('\n', match_obj.end())
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end].strip()
    # TOC lines typically end with just a page number
    if re.search(r'\s+\d{1,3}\s*$', line):
        return True
    return False


def identify_sections_per_page(page_texts):
    """
    Scan every page and identify which financial sub-document sections start on which page.
    Returns a list of dicts: [{"doc_type": ..., "start_page": ...}, ...]
    Skips "(continued)" headers, TOC pages, and TOC-style lines to avoid duplicates.
    """
    # Step 1: identify TOC pages so we can skip them entirely
    toc_pages = set()
    for page_num, text in page_texts.items():
        if _is_toc_page(text):
            toc_pages.add(page_num)

    raw_hits = []

    for page_num, text in sorted(page_texts.items()):
        # Skip entire TOC pages
        if page_num in toc_pages:
            continue

        for section_name, pattern in SECTION_PATTERNS:
            matches = list(pattern.finditer(text))
            for m in matches:
                # Get surrounding context for continuation check
                ctx_start = max(0, m.start() - 10)
                ctx_end = min(len(text), m.end() + 120)
                context = text[ctx_start:ctx_end]

                # Skip if this is a "(continued)" or "(cont'd)" reference
                if CONTINUATION_PATTERN.search(context):
                    continue

                # Skip if this match is on a TOC-style line
                if _is_toc_line(text, m):
                    continue

                raw_hits.append({
                    "doc_type": section_name,
                    "start_page": page_num,
                    "match_pos": m.start()
                })

    # De-duplicate: keep first occurrence of each section type
    seen = set()
    unique_hits = []
    for hit in raw_hits:
        key = hit["doc_type"]
        if key not in seen:
            seen.add(key)
            unique_hits.append(hit)

    # Sort by (start_page, match_pos)
    unique_hits.sort(key=lambda x: (x["start_page"], x["match_pos"]))
    return unique_hits
