"""Abbreviation-protected Indic NLP sentence segmentation & script-aware word length (code points vs aksharas)."""

import json
import re
from pathlib import Path
import numpy as np
import regex
from scipy import stats
from indicnlp.tokenize import sentence_tokenize

CLEAN_SENT_FILE = Path("hindi_clean_for_sentences.txt")
CLEAN_VOCAB_FILE = Path("results/clean_vocab.txt")
SENTENCES_OUT = Path("hindi_sentences.txt")
OUT_JSON = Path("results/length_stats.json")

DEVA_WORD_RE = re.compile(r"[\u0901-\u0963\u0971-\u097F\u200C\u200D]+")

# Common Hindi & English abbreviations that contain periods and must not trigger sentence breaks
ABBREVIATIONS = [
    "डॉ.",
    "श्री.",
    "श्रीमती.",
    "प्रो.",
    "नं.",
    "कि.",
    "वि.",
    "ई.",
    "ई.पू.",
    "पृ.",
    "सं.",
    "रु.",
    "स्व.",
    "पं.",
    "मा.",
    "Dr.",
    "Mr.",
    "Mrs.",
    "Ms.",
    "Prof.",
    "No.",
    "vs.",
    "etc.",
]

# Sort longest first so multi-dot abbreviations like ई.पू. match before ई.
ABBREVIATIONS_SORTED = sorted(ABBREVIATIONS, key=len, reverse=True)
ABBR_TO_TOKEN = {abbr: f"__ABBR{i}__" for i, abbr in enumerate(ABBREVIATIONS_SORTED)}
TOKEN_TO_ABBR = {v: k for k, v in ABBR_TO_TOKEN.items()}


def protect_abbrevs(text: str) -> str:
    for abbr, token in ABBR_TO_TOKEN.items():
        text = text.replace(abbr, token)
    return text


def restore_abbrevs(text: str) -> str:
    for token, abbr in TOKEN_TO_ABBR.items():
        text = text.replace(token, abbr)
    return text


def summarize_array(arr: np.ndarray) -> dict:
    mode_res = stats.mode(arr, keepdims=False)
    return {
        "count": int(len(arr)),
        "mean": round(float(arr.mean()), 2),
        "median": round(float(np.median(arr)), 2),
        "mode": int(mode_res.mode),
        "std": round(float(arr.std()), 2),
        "min": int(arr.min()),
        "max": int(arr.max()),
        "p95": round(float(np.percentile(arr, 95)), 2),
        "p99": round(float(np.percentile(arr, 99)), 2),
    }


def main():
    if not CLEAN_SENT_FILE.exists() or not CLEAN_VOCAB_FILE.exists():
        raise FileNotFoundError("Run step3 and step4 first.")

    print("Running abbreviation-protected Indic NLP sentence segmentation (lang='hi')...")
    sent_lengths = []
    sample_sentences = []
    total_sentences = 0

    with open(CLEAN_SENT_FILE, "r", encoding="utf-8") as fin, open(
        SENTENCES_OUT, "w", encoding="utf-8", newline="\n"
    ) as fout:
        for line in fin:
            para = line.strip()
            if not para:
                continue
            protected = protect_abbrevs(para)
            splits = sentence_tokenize.sentence_split(protected, lang="hi")
            for sp in splits:
                restored = restore_abbrevs(sp).strip()
                words = DEVA_WORD_RE.findall(restored)
                if len(words) < 2:
                    continue
                fout.write(restored + "\n")
                sent_lengths.append(len(words))
                total_sentences += 1
                if len(sample_sentences) < 12 and 10 <= len(words) <= 28:
                    sample_sentences.append(restored)

    print(f"Segmented {total_sentences:,} clean Hindi sentences -> {SENTENCES_OUT}")

    print("Measuring Unicode code points vs visual aksharas (\\X) across clean vocabulary...")
    codepoint_lengths = []
    akshara_lengths = []
    grapheme_re = regex.compile(r"\X")

    with open(CLEAN_VOCAB_FILE, "r", encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if not w:
                continue
            codepoint_lengths.append(len(w))
            akshara_lengths.append(len(grapheme_re.findall(w)))

    sent_arr = np.array(sent_lengths, dtype=np.int32)
    cp_arr = np.array(codepoint_lengths, dtype=np.int32)
    ak_arr = np.array(akshara_lengths, dtype=np.int32)

    np.save(Path("results/sentence_lengths.npy"), sent_arr)
    np.save(Path("results/word_codepoints.npy"), cp_arr)
    np.save(Path("results/word_aksharas.npy"), ak_arr)

    sent_summary = summarize_array(sent_arr)
    cp_summary = summarize_array(cp_arr)
    ak_summary = summarize_array(ak_arr)
    inflation = round(cp_summary["mean"] / ak_summary["mean"], 2) if ak_summary["mean"] else 0.0

    # Illustrative Hindi word example (e.g. हिन्दी or संस्कृत or प्रौद्योगिकी)
    examples = {}
    for word in ["हिन्दी", "संस्कृत", "प्रौद्योगिकी", "स्वतंत्रता"]:
        clusters = grapheme_re.findall(word)
        examples[word] = {
            "code_points": len(word),
            "code_point_hex": [f"U+{ord(c):04X}" for c in word],
            "aksharas": len(clusters),
            "clusters": clusters,
        }

    payload = {
        "total_sentences": total_sentences,
        "sentence_length_words": sent_summary,
        "word_length_codepoints": cp_summary,
        "word_length_aksharas": ak_summary,
        "codepoint_to_akshara_ratio": inflation,
        "sample_sentences": sample_sentences,
        "akshara_examples": examples,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== LENGTH DISTRIBUTIONS ===")
    print("Sentence Length (Words):", sent_summary)
    print("Word Length (Code Pts) :", cp_summary)
    print("Word Length (Aksharas) :", ak_summary)
    print(f"Code-point inflation   : {inflation}x")


if __name__ == "__main__":
    main()
