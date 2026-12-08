"""Pass 1 (raw) vs Pass 2 (clean) lexical profiling, Zipf fitting, and per-corpus comparison."""

import json
import math
from collections import Counter
from pathlib import Path
import numpy as np

RAW_UTF8 = Path("hindi_utf8.txt")
CLEAN_WORDS = Path("hindi_clean_words.txt")
OUT_JSON = Path("results/lexical_stats.json")
OUT_TXT = Path("results/analysis_summary.txt")

THRESHOLDS = (0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99)


def analyze_corpus(filepath: Path, label: str) -> tuple[dict, Counter]:
    counter = Counter()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                counter.update(line.split())

    total_tokens = sum(counter.values())
    total_types = len(counter)
    ttr = (total_types / total_tokens) if total_tokens else 0.0
    sorted_items = counter.most_common()
    hapax_count = sum(1 for _, c in sorted_items if c == 1)
    hapax_pct = (hapax_count / total_types * 100.0) if total_types else 0.0

    coverage = {}
    cum = 0
    idx = 0
    for t in THRESHOLDS:
        target = total_tokens * t
        while idx < total_types and cum < target:
            cum += sorted_items[idx][1]
            idx += 1
        coverage[str(int(t * 100))] = {
            "types_needed": idx,
            "pct_of_types": round(idx / total_types * 100.0, 4) if total_types else 0.0,
            "tokens_covered": cum,
        }

    # Zipf exponent alpha via ordinary least squares on log10(rank) vs log10(freq)
    # Use ranks 1..min(V, 100000) to avoid flat finite-sample plateau distorting slope
    zipf_alpha = 0.0
    if total_types > 10:
        max_r = min(total_types, 100000)
        ranks = np.arange(1, max_r + 1, dtype=np.float64)
        freqs = np.array([c for _, c in sorted_items[:max_r]], dtype=np.float64)
        slope, _ = np.polyfit(np.log10(ranks), np.log10(freqs), 1)
        zipf_alpha = round(float(-slope), 4)

    stats = {
        "label": label,
        "total_tokens": total_tokens,
        "total_types": total_types,
        "ttr": round(ttr, 6),
        "hapax_count": hapax_count,
        "hapax_pct": round(hapax_pct, 2),
        "zipf_alpha": zipf_alpha,
        "top_25": [
            {
                "rank": r,
                "token": tok,
                "freq": freq,
                "pct": round(freq / total_tokens * 100.0, 4) if total_tokens else 0.0,
            }
            for r, (tok, freq) in enumerate(sorted_items[:25], start=1)
        ],
        "coverage": coverage,
    }
    return stats, counter


def main():
    if not RAW_UTF8.exists() or not CLEAN_WORDS.exists():
        raise FileNotFoundError("Run step2 and step3 before step4.")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    print("Profiling Pass 1 (Raw Combined Corpus)...")
    raw_stats, raw_counter = analyze_corpus(RAW_UTF8, "Raw Combined Corpus")

    print("Profiling Pass 2 (Clean Combined Corpus)...")
    clean_stats, clean_counter = analyze_corpus(CLEAN_WORDS, "Clean Combined Corpus")

    # Save rank-frequency curve arrays (downsampled smoothly for plotting)
    sorted_freqs = np.array([c for _, c in clean_counter.most_common()], dtype=np.int64)
    np.save(Path("results/clean_sorted_freqs.npy"), sorted_freqs)

    # Save clean vocabulary list for akshara vs code-point measurement in step 5
    with open("results/clean_vocab.txt", "w", encoding="utf-8", newline="\n") as f:
        for tok, _ in clean_counter.most_common():
            f.write(tok + "\n")

    # Per-source raw vs clean comparison
    source_stats = {}
    for raw_p in sorted(Path("corpus_sources").glob("*_raw.txt")):
        key = raw_p.stem.replace("_raw", "")
        clean_p = Path("corpus_sources") / f"{key}_clean_words.txt"
        print(f"  Profiling source '{key}' (raw & clean)...")
        s_raw, _ = analyze_corpus(raw_p, f"{key} (raw)")
        s_clean, _ = analyze_corpus(clean_p, f"{key} (clean)")
        # Keep summary without massive top_25 duplication if needed, or keep top 10
        s_raw["top_25"] = s_raw["top_25"][:10]
        s_clean["top_25"] = s_clean["top_25"][:10]
        source_stats[key] = {"raw": s_raw, "clean": s_clean}

    def pct_change(old, new):
        return round((new - old) / old * 100.0, 2) if old else 0.0

    comparison = {
        "tokens_change_pct": pct_change(raw_stats["total_tokens"], clean_stats["total_tokens"]),
        "types_change_pct": pct_change(raw_stats["total_types"], clean_stats["total_types"]),
        "types_removed": raw_stats["total_types"] - clean_stats["total_types"],
        "ttr_change_pct": pct_change(raw_stats["ttr"], clean_stats["ttr"]),
        "hapax_change_pct": pct_change(raw_stats["hapax_count"], clean_stats["hapax_count"]),
        "cov50_change_pct": pct_change(
            raw_stats["coverage"]["50"]["types_needed"],
            clean_stats["coverage"]["50"]["types_needed"],
        ),
        "cov90_change_pct": pct_change(
            raw_stats["coverage"]["90"]["types_needed"],
            clean_stats["coverage"]["90"]["types_needed"],
        ),
        "cov95_change_pct": pct_change(
            raw_stats["coverage"]["95"]["types_needed"],
            clean_stats["coverage"]["95"]["types_needed"],
        ),
    }

    payload = {
        "raw": raw_stats,
        "clean": clean_stats,
        "comparison": comparison,
        "sources": source_stats,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Human-readable summary
    lines = [
        "=== MULTI-CORPUS HINDI LEXICAL ANALYSIS SUMMARY ===",
        f"Raw   : N={raw_stats['total_tokens']:,}, V={raw_stats['total_types']:,}, TTR={raw_stats['ttr']:.6f}, Hapax={raw_stats['hapax_count']:,} ({raw_stats['hapax_pct']}%)",
        f"Clean : N={clean_stats['total_tokens']:,}, V={clean_stats['total_types']:,}, TTR={clean_stats['ttr']:.6f}, Hapax={clean_stats['hapax_count']:,} ({clean_stats['hapax_pct']}%), Zipf alpha={clean_stats['zipf_alpha']}",
        f"Delta : Tokens {comparison['tokens_change_pct']}%, Types {comparison['types_change_pct']}%, 90%-cov types {comparison['cov90_change_pct']}%",
        "",
        "Coverage Comparison (Raw vs Clean):",
    ]
    for t in ("10", "25", "50", "75", "90", "95", "99"):
        rc = raw_stats["coverage"][t]
        cc = clean_stats["coverage"][t]
        lines.append(
            f"  {t:>2s}% -> Raw: {rc['types_needed']:>8,d} ({rc['pct_of_types']:6.3f}%) | "
            f"Clean: {cc['types_needed']:>8,d} ({cc['pct_of_types']:6.3f}%)"
        )
    lines.append("\nTop 15 Clean Hindi Words:")
    for item in clean_stats["top_25"][:15]:
        lines.append(f"  {item['rank']:2d}. {item['token']:15s} -> {item['freq']:,} ({item['pct']:.2f}%)")

    summary_text = "\n".join(lines)
    OUT_TXT.write_text(summary_text, encoding="utf-8")
    print(summary_text)


if __name__ == "__main__":
    main()
