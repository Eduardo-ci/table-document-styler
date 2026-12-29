"""Portable fallback when Python is on PATH but the console scripts directory is not."""

from table_document_styler.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
