from pathlib import Path
from collections import Counter
import argparse


def inspect_folder(folder_path: str) -> None:
    folder = Path(folder_path).expanduser()

    if not folder.exists():
        print(f"ERROR: Folder does not exist: {folder}")
        return

    if not folder.is_dir():
        print(f"ERROR: This is not a folder: {folder}")
        return

    files = [p for p in folder.rglob("*") if p.is_file()]

    if not files:
        print("No files found in the selected folder.")
        return

    extensions = Counter(
        file.suffix.lower() or "[no extension]"
        for file in files
    )

    total_size = sum(file.stat().st_size for file in files)

    print("\n======================================")
    print("       DPR DOCUMENT INVENTORY")
    print("======================================")

    print(f"Total files: {len(files)}")
    print(f"Total size: {total_size / (1024 * 1024):.2f} MB")

    print("\nFile types:")

    for extension, count in sorted(extensions.items()):
        print(f"{extension}: {count}")

    print("\n======================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Inspect a folder of DPR sample documents."
    )

    parser.add_argument(
        "folder",
        help="Path to the downloaded sample documents folder"
    )

    args = parser.parse_args()
    inspect_folder(args.folder)