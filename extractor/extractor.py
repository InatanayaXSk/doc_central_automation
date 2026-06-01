import os
import json
import re
import fitz  # PyMuPDF
from patterns import (
    identify_sections_per_page,
    extract_field,
    ENTITY_PATTERNS,
    PROPERTY_ADDRESS_PATTERNS,
    DATE_PATTERNS,
    LOAN_NUMBER_PATTERNS,
)


def extract_text_with_pages(filepath):
    """
    Extracts text from a PDF file preserving page numbers.
    Returns dict {page_num(1-indexed): text} and total page count.
    """
    page_texts = {}
    try:
        with fitz.open(filepath) as doc:
            for page_num in range(len(doc)):
                page_texts[page_num + 1] = doc[page_num].get_text("text")
            return page_texts, len(doc)
    except Exception as e:
        print(f"  [ERROR] Could not read {filepath}: {e}")
        return None, 0


def compute_page_ranges(sections, total_pages):
    """
    Given a sorted list of sections with start_page, compute end_page for each.
    Each section runs from its start_page to (next_section_start - 1).
    The last section runs to total_pages.
    Ensures end_page >= start_page always.
    """
    for i, sec in enumerate(sections):
        if i + 1 < len(sections):
            next_start = sections[i + 1]["start_page"]
            # If next section starts on the same page, this section is just that page
            # Otherwise it ends on the page before the next section starts
            sec["end_page"] = max(sec["start_page"], next_start - 1)
        else:
            sec["end_page"] = total_pages
    return sections


def process_document(filepath):
    """
    Processes a single PDF and extracts metadata for EVERY sub-document
    (section) found inside it.  Returns a list of metadata dicts.
    """
    filename = os.path.basename(filepath)
    page_texts, total_pages = extract_text_with_pages(filepath)

    if not page_texts or total_pages == 0:
        return []

    # --- Global fields (extracted from the first few pages) ---
    header_text = "\n".join(
        page_texts[i] for i in range(1, min(5, total_pages + 1))
    )
    full_text = "\n".join(page_texts[p] for p in sorted(page_texts))

    # Entity / property name
    entity_name = extract_field(header_text, ENTITY_PATTERNS, "entity")
    if not entity_name:
        entity_name = extract_field(full_text, ENTITY_PATTERNS, "entity")

    property_address = extract_field(header_text, PROPERTY_ADDRESS_PATTERNS, "address")
    if not property_address:
        property_address = extract_field(full_text, PROPERTY_ADDRESS_PATTERNS, "address")

    # Combine into a single property-name (prefer entity, append address if different)
    if entity_name and property_address:
        property_name = f"{entity_name} | {property_address}"
    elif entity_name:
        property_name = entity_name
    elif property_address:
        property_name = property_address
    else:
        property_name = "Not Found"

    # Document date
    doc_date = extract_field(header_text, DATE_PATTERNS, "doc_date")
    if not doc_date:
        doc_date = extract_field(full_text, DATE_PATTERNS, "doc_date")

    # Loan / commission file number
    loan_number = extract_field(header_text, LOAN_NUMBER_PATTERNS, "loan_number")
    if not loan_number:
        loan_number = extract_field(full_text, LOAN_NUMBER_PATTERNS, "loan_number")

    # --- Per-section identification ---
    sections = identify_sections_per_page(page_texts)

    if not sections:
        # Fallback: treat the entire document as one section
        sections = [{
            "doc_type": "Unknown Document Type",
            "start_page": 1,
        }]

    sections = compute_page_ranges(sections, total_pages)

    results = []
    for sec in sections:
        start = sec["start_page"]
        end = sec["end_page"]
        pages_str = f"{start}-{end}" if start != end else str(start)

        # Try to get a section-specific date from the section's own pages
        section_text = "\n".join(
            page_texts[p] for p in range(start, min(start + 2, end + 1))
        )
        section_date = extract_field(section_text, DATE_PATTERNS, "doc_date")

        results.append({
            "doc-type": sec["doc_type"],
            "property-name": property_name,
            "doc-date": section_date if section_date else (doc_date if doc_date else "Not Found"),
            "pages": pages_str,
            "loan-number": loan_number if loan_number else "Not Found",
            "source-file": filename,
        })

    return results


def batch_process(directory_path):
    """Process all PDFs in a directory."""
    results = {}
    if not os.path.isdir(directory_path):
        print(f"Error: {directory_path} is not a valid directory.")
        return results

    for filename in sorted(os.listdir(directory_path)):
        if filename.lower().endswith(".pdf"):
            filepath = os.path.join(directory_path, filename)
            print(f"Processing: {filename}")
            metadata_list = process_document(filepath)
            if metadata_list:
                results[filename] = metadata_list
                print(f"  Found {len(metadata_list)} section(s)")
            else:
                print(f"  [WARN] No metadata extracted")

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Extract metadata from financial documents (SEC filings, real estate docs)."
    )
    parser.add_argument(
        "path",
        help="Path to a PDF file or a directory containing PDF files.",
    )
    parser.add_argument(
        "--output-dir", "-d",
        default=None,
        help="Directory to save individual .jsonl files.  Defaults to same directory as input.",
    )
    parser.add_argument(
        "--combined", "-c",
        default=None,
        help="Optional: also write a single combined JSON file.",
    )
    args = parser.parse_args()

    all_results = {}

    if os.path.isfile(args.path):
        if args.path.lower().endswith(".pdf"):
            fname = os.path.basename(args.path)
            data = process_document(args.path)
            if data:
                all_results[fname] = data
        else:
            print("Please provide a PDF file.")
    elif os.path.isdir(args.path):
        all_results = batch_process(args.path)
    else:
        print("Invalid path provided.")

    output_dir = args.output_dir or (
        os.path.dirname(args.path) if os.path.isfile(args.path) else args.path
    )
    os.makedirs(output_dir, exist_ok=True)

    for filename, entries in all_results.items():
        jsonl_name = os.path.splitext(filename)[0] + ".jsonl"
        jsonl_path = os.path.join(output_dir, jsonl_name)
        with open(jsonl_path, "w", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"  -> Saved: {jsonl_path}  ({len(entries)} records)")

    # Optional combined output
    if args.combined:
        with open(args.combined, "w", encoding="utf-8") as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        print(f"  -> Combined JSON saved: {args.combined}")

    # Summary
    total = sum(len(v) for v in all_results.values())
    print(f"\nDone. Processed {len(all_results)} file(s), extracted {total} section(s) total.")
