"""Raw noise audit and dual-output regex cleaning for Hindi (Devanagari) corpus."""

import json
import re
from collections import Counter
from pathlib import Path

UTF8_FILE = Path("hindi_utf8.txt")
CLEAN_WORDS_FILE = Path("hindi_clean_words.txt")
CLEAN_SENT_FILE = Path("hindi_clean_for_sentences.txt")
OUT_JSON = Path("results/noise_audit.json")

# Compiled cleaning regexes (single streaming pass)
URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+")
KEEP_SENT_RE = re.compile(r"[^\u0900-\u097F\u200C\u200D\s.?!|]")
KEEP_WORDS_RE = re.compile(r"[^\u0901-\u0963\u0971-\u097F\u200C\u200D\s]")
MULTI_SPACE_RE = re.compile(r"\s+")

# Noise audit regexes on raw unique word types
PUNCT_ATTACHED_RE = re.compile(
    r"[\u0900-\u097F][.,!?;:\"'()\[\]\-।॥=/*]|[.,!?;:\"'()\[\]\-।॥=/*][\u0900-\u097F]"
)
LATIN_RE = re.compile(r"[A-Za-z]")
DIGITS_RE = re.compile(r"[0-9\u0966-\u096F]")
ZWJ_RE = re.compile(r"[\u200C\u200D]")
DEVA_CHAR_RE = re.compile(r"[\u0901-\u0963\u0971-\u097F]")


def audit_raw_vocab(path: Path) -> dict:
    counter = Counter()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                counter.update(line.split())

    total_tokens = sum(counter.values())
    total_types = len(counter)

    attached_punct = []
    latin = []
    digits = []
    zwj = []

    for tok, freq in counter.most_common():
        if PUNCT_ATTACHED_RE.search(tok):
            attached_punct.append((tok, freq))
        if LATIN_RE.search(tok):
            latin.append((tok, freq))
        if DIGITS_RE.search(tok):
            digits.append((tok, freq))
        if ZWJ_RE.search(tok) and DEVA_CHAR_RE.search(tok):
            zwj.append((tok, freq))

    def fmt(items):
        return {
            "affected_types": len(items),
            "pct_of_raw_v": round(len(items) / total_types * 100, 3) if total_types else 0.0,
            "affected_tokens": sum(f for _, f in items),
            "examples": [{"token": t, "freq": f} for t, f in items[:10]],
        }

    return {
        "raw_tokens": total_tokens,
        "raw_types": total_types,
        "categories": {
            "attached_punctuation": fmt(attached_punct),
            "english_latin": fmt(latin),
            "digits_numerals": fmt(digits),
            "zwj_zwnj": fmt(zwj),
        },
    }


def clean_stream(src: Path, words_out: Path, sent_out: Path | None = None) -> dict:
    lines_in = 0
    lines_out = 0
    with open(src, "r", encoding="utf-8") as fin, open(
        words_out, "w", encoding="utf-8", newline="\n"
    ) as fwords:
        fsent = open(sent_out, "w", encoding="utf-8", newline="\n") if sent_out else None
        try:
            for line in fin:
                lines_in += 1
                stripped = line.strip()
                if not stripped:
                    if fsent:
                        fsent.write("\n")
                    continue

                no_url = URL_RE.sub(" ", stripped)

                w_clean = KEEP_WORDS_RE.sub(" ", no_url)
                w_clean = MULTI_SPACE_RE.sub(" ", w_clean).strip()
                if w_clean:
                    fwords.write(w_clean + "\n")
                    lines_out += 1

                if fsent:
                    s_clean = KEEP_SENT_RE.sub(" ", no_url)
                    s_clean = MULTI_SPACE_RE.sub(" ", s_clean).strip()
                    fsent.write((s_clean + "\n") if s_clean else "\n")
        finally:
            if fsent:
                fsent.close()
    return {"lines_in": lines_in, "non_empty_word_lines": lines_out}


def main():
    if not UTF8_FILE.exists():
        raise FileNotFoundError(f"{UTF8_FILE} not found. Run step2_validate_encoding.py first.")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    print("Auditing raw vocabulary noise on combined corpus...")
    combined_audit = audit_raw_vocab(UTF8_FILE)

    print("Running dual-output cleaning on combined corpus...")
    clean_info = clean_stream(UTF8_FILE, CLEAN_WORDS_FILE, CLEAN_SENT_FILE)

    source_audits = {}
    for p in sorted(Path("corpus_sources").glob("*_raw.txt")):
        key = p.stem.replace("_raw", "")
        print(f"  Auditing & cleaning source: {key}...")
        source_audits[key] = audit_raw_vocab(p)
        clean_stream(p, Path("corpus_sources") / f"{key}_clean_words.txt", None)

    result = {
        "combined_audit": combined_audit,
        "cleaning_io": clean_info,
        "source_audits": source_audits,
    }
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== RAW NOISE AUDIT SUMMARY ===")
    for name, cat in combined_audit["categories"].items():
        ex = [x["token"] for x in cat["examples"][:5]]
        print(f"  {name:22s}: {cat['affected_types']:>9,d} types ({cat['pct_of_raw_v']:6.2f}%) | ex={ex}")


if __name__ == "__main__":
    main()
