"""
Batch runner: processes all PDFs in the root folder and writes individual .jsonl files.
"""
import os
import sys

# Add extractor module to path
extractor_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extractor")
sys.path.insert(0, extractor_dir)

from extractor import batch_process
import json

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

print(f"Scanning: {ROOT_DIR}")
print("=" * 70)

results = batch_process(ROOT_DIR)

# Write individual .jsonl files
for filename, entries in results.items():
    jsonl_name = os.path.splitext(filename)[0] + ".jsonl"
    jsonl_path = os.path.join(ROOT_DIR, jsonl_name)
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"\n--- {jsonl_name} ({len(entries)} records) ---")
    for entry in entries:
        print(json.dumps(entry, indent=2, ensure_ascii=False))

total = sum(len(v) for v in results.values())
print(f"\n{'=' * 70}")
print(f"Done. {len(results)} file(s), {total} section(s) extracted.")
