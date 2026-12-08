"""Encoding, BOM, and line-ending validation (Python equivalent of file/wc/dos2unix/iconv)."""

import json
from pathlib import Path

RAW_FILE = Path("hindi_raw.txt")
UTF8_FILE = Path("hindi_utf8.txt")
OUT_JSON = Path("results/validation_stats.json")


def validate_file(src: Path, dst: Path | None = None) -> dict:
    raw_bytes = src.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    had_crlf = b"\r\n" in raw_bytes

    # Strict UTF-8 validation (equivalent to iconv -f UTF-8 -t UTF-8)
    encoding_valid = True
    try:
        text = raw_bytes.decode("utf-8-sig" if has_bom else "utf-8", errors="strict")
    except UnicodeDecodeError:
        encoding_valid = False
        text = raw_bytes.decode("utf-8", errors="replace")

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    out_bytes = normalized.encode("utf-8")

    if dst is not None:
        dst.write_bytes(out_bytes)

    lines = normalized.count("\n")
    words = len(normalized.split())
    return {
        "file": str(dst or src),
        "raw_bytes": len(raw_bytes),
        "utf8_bytes": len(out_bytes),
        "utf8_mb": round(len(out_bytes) / (1024 * 1024), 2),
        "has_bom": has_bom,
        "had_crlf": had_crlf,
        "strict_utf8_valid": encoding_valid,
        "lines": lines,
        "whitespace_words": words,
        "characters": len(normalized),
    }


def main():
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"{RAW_FILE} not found. Run step1_ingest_corpora.py first.")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    main_stats = validate_file(RAW_FILE, UTF8_FILE)

    per_source = {}
    for p in sorted(Path("corpus_sources").glob("*_raw.txt")):
        key = p.stem.replace("_raw", "")
        per_source[key] = validate_file(p, None)

    result = {"combined": main_stats, "sources": per_source}
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== ENCODING & LINE-ENDING VALIDATION ===")
    print(f"File              : {main_stats['file']}")
    print(f"Strict UTF-8 Valid: {main_stats['strict_utf8_valid']} (BOM={main_stats['has_bom']}, CRLF={main_stats['had_crlf']})")
    print(f"Lines / Words     : {main_stats['lines']:,} / {main_stats['whitespace_words']:,}")
    print(f"Size              : {main_stats['utf8_bytes']:,} bytes ({main_stats['utf8_mb']} MB)")


if __name__ == "__main__":
    main()
