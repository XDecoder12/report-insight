from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import openpyxl
import pymupdf


KEYWORDS = {
    "boq": ("bill of quantities", "boq", "quantity", "rate", "amount"),
    "schedule": ("schedule", "technical schedule", "carriageway", "chainage", "design speed"),
    "drawing": ("drawing", "cross section", "plan and profile", "alignment", "typical"),
}


def _inspect_pdf(file_path: Path) -> dict:
    info = {
        "pages": 0,
        "text_pages": 0,
        "low_text_pages": 0,
        "image_pages": 0,
        "signals": [],
        "difficulty": "UNKNOWN",
        "note": "",
    }
    try:
        with pymupdf.open(file_path) as doc:
            info["pages"] = len(doc)
            found_signals = set()

            for page in doc:
                text = page.get_text("text").strip()
                images = page.get_images(full=False)

                if len(text) >= 50:
                    info["text_pages"] += 1
                else:
                    info["low_text_pages"] += 1

                if images:
                    info["image_pages"] += 1

                lowered = text.lower()
                for label, terms in KEYWORDS.items():
                    if any(term in lowered for term in terms):
                        found_signals.add(label)

            info["signals"] = sorted(found_signals)

            if info["pages"] == 0:
                info["difficulty"] = "HIGH"
                info["note"] = "Empty PDF"
            elif info["low_text_pages"] == info["pages"]:
                info["difficulty"] = "HIGH (Scanned/OCR)"
            elif info["low_text_pages"] > 0:
                info["difficulty"] = "MEDIUM (Mixed text + scanned/drawings)"
            else:
                info["difficulty"] = "LOW (Digital text)"
    except Exception as exc:
        info["difficulty"] = "ERROR"
        info["note"] = str(exc)

    return info


def _inspect_excel(file_path: Path) -> dict:
    info = {
        "sheets": [],
        "difficulty": "LOW (Structured Excel)",
        "note": "",
    }
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        for name in wb.sheetnames:
            ws = wb[name]
            info["sheets"].append(f"{name} (~{ws.max_row}x{ws.max_column})")
        wb.close()
    except Exception as exc:
        info["difficulty"] = "ERROR"
        info["note"] = str(exc)

    return info


def inspect_folder(folder_path: str) -> None:
    folder = Path(folder_path).expanduser()

    if not folder.exists() or not folder.is_dir():
        print(f"ERROR: Invalid folder path: {folder}")
        return

    files = sorted(
        (p for p in folder.rglob("*") if p.is_file() and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )

    if not files:
        print("No files found in the selected folder.")
        return

    extensions = Counter(f.suffix.lower() or "[no ext]" for f in files)
    total_size_mb = sum(f.stat().st_size for f in files) / (1024 * 1024)

    print("\n============================================================")
    print("               DPR SAMPLE DOCUMENT INVENTORY")
    print("============================================================")
    print(f"Total files : {len(files)}")
    print(f"Total size  : {total_size_mb:.2f} MB")
    print("File types  :", ", ".join(f"{ext}={cnt}" for ext, cnt in sorted(extensions.items())))
    print("------------------------------------------------------------")

    for idx, file_path in enumerate(files, start=1):
        rel = file_path.relative_to(folder)
        size_mb = file_path.stat().st_size / (1024 * 1024)
        ext = file_path.suffix.lower()

        print(f"\n[{idx}] {rel} ({size_mb:.2f} MB)")
        if ext == ".pdf":
            res = _inspect_pdf(file_path)
            print(
                f"    PDF | Pages: {res['pages']} | Text: {res['text_pages']} | "
                f"Low-text/Scanned: {res['low_text_pages']} | Image pages: {res['image_pages']}"
            )
            print(f"    Signals: {', '.join(res['signals']) or 'none'} | Difficulty: {res['difficulty']}")
            if res["note"]:
                print(f"    Note: {res['note']}")
        elif ext in {".xlsx", ".xlsm"}:
            res = _inspect_excel(file_path)
            print(f"    EXCEL | Sheets ({len(res['sheets'])}): {', '.join(res['sheets']) or 'none'}")
            print(f"    Difficulty: {res['difficulty']}")
            if res["note"]:
                print(f"    Note: {res['note']}")
        else:
            print(f"    OTHER ({ext or 'no ext'}) | Not directly supported by PDF/XLSX extractor")

    print("\n============================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect a folder of DPR sample documents.")
    parser.add_argument("folder", help="Path to the downloaded sample documents folder")
    args = parser.parse_args()
    inspect_folder(args.folder)
