"""Stage 7: NLP-ready lexical cleaning — Indic Unicode normalization, stop-word removal,
Snowball Hindi stemming, vocabulary/hapax collapse analysis, and bigram collocations.
"""

import json
import re
from collections import Counter
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import snowballstemmer
from indicnlp.normalize.indic_normalize import IndicNormalizerFactory

SENTENCES_IN = Path("hindi_sentences.txt")
CLEAN_WORDS_IN = Path("hindi_clean_words.txt")
NLP_READY_OUT = Path("hindi_nlp_ready.txt")
RESULTS_OUT = Path("results/lexical_nlp_stats.json")
PLOT_OUT = Path("plots/fig6_lexical_nlp_pipeline.png")
SAMPLE_OUT = Path("samples/7_hindi_nlp_ready_sample.txt")

DEVA_WORD_RE = re.compile(r"[\u0901-\u0963\u0971-\u097F\u200C\u200D]+")

# Verified Hindi closed-class stop-word list (postpositions, auxiliaries, pronouns, conjunctions, particles)
HINDI_STOPWORDS = {
    "के", "में", "है", "की", "और", "से", "का", "को", "हैं", "पर", "ने", "एक", "भी", "कि", "लिए",
    "किया", "इस", "नहीं", "था", "यह", "कर", "गया", "ही", "हो", "करने", "थे", "थी", "साथ", "जा",
    "रहा", "रहे", "रही", "तो", "तथा", "एवं", "या", "लेकिन", "परंतु", "मगर", "किंतु", "अथवा",
    "वह", "वे", "ये", "उसे", "उस", "उन", "उनके", "उनकी", "उनका", "उन्हें", "उन्होंने", "इसे", "इसकी",
    "इसके", "इसका", "इन्हें", "इन", "हम", "हमें", "हमारे", "हमारी", "हमारा", "आप", "तुम", "मैं",
    "मुझे", "मेरे", "मेरी", "मेरा", "जो", "जिसे", "जिस", "जिन", "जिसके", "जिसकी", "जिसका",
    "क्या", "कौन", "कब", "कहाँ", "कहां", "कैसे", "क्यों", "कुछ", "कोई", "सब", "सभी", "बहुत",
    "अधिक", "कम", "तब", "जब", "यहाँ", "यहां", "वहाँ", "वहां", "जहाँ", "जहां", "अब", "अभी",
    "तक", "बाद", "पहले", "पूर्व", "द्वारा", "बिना", "अंदर", "बाहर", "ऊपर", "नीचे", "पास",
    "हुआ", "हुई", "हुए", "होता", "होती", "होते", "होगा", "होगी", "होंगे", "सकता", "सकती",
    "सकते", "सके", "गई", "गये", "गए", "करते", "करता", "करती", "कीजिए", "कहते", "कहा",
    "दिया", "दिए", "दी", "ले", "लिया", "लिए", "जाता", "जाती", "जाते", "रखा", "वाली", "वाले",
    "वाला", "अपने", "अपनी", "अपना", "स्वयं", "खुद", "ही", "तो", "भी", "न", "ना", "मत", "सिर्फ",
    "केवल", "यदि", "अगर", "क्योंकि", "इसलिए", "अतः", "जबकि", "हालांकि", "फिर", "व", "दो", "तीन",
}


def compute_metrics(counter: Counter) -> dict:
    total_tokens = sum(counter.values())
    total_types = len(counter)
    ttr = (total_types / total_tokens) if total_tokens else 0.0
    sorted_items = counter.most_common()
    hapax = sum(1 for _, c in sorted_items if c == 1)
    hapax_pct = (hapax / total_types * 100.0) if total_types else 0.0

    cov = {}
    cum, idx = 0, 0
    for thr in (0.50, 0.90, 0.95):
        target = total_tokens * thr
        while idx < total_types and cum < target:
            cum += sorted_items[idx][1]
            idx += 1
        cov[str(int(thr * 100))] = idx

    return {
        "total_tokens": total_tokens,
        "total_types": total_types,
        "ttr": round(ttr, 6),
        "hapax_count": hapax,
        "hapax_pct": round(hapax_pct, 2),
        "cov50": cov["50"],
        "cov90": cov["90"],
        "cov95": cov["95"],
        "top_20": [{"token": t, "freq": f} for t, f in sorted_items[:20]],
    }


def main():
    if not SENTENCES_IN.exists() or not CLEAN_WORDS_IN.exists():
        raise FileNotFoundError("Run step3-step5 first.")

    normalizer = IndicNormalizerFactory().get_normalizer("hi", remove_nuktas=False)
    stemmer = snowballstemmer.stemmer("hindi")

    norm_cache: dict[str, str] = {}
    stem_cache: dict[str, str] = {}

    def get_norm(w: str) -> str:
        res = norm_cache.get(w)
        if res is None:
            res = normalizer.normalize(w)
            norm_cache[w] = res
        return res

    def get_stem(nw: str) -> str:
        res = stem_cache.get(nw)
        if res is None:
            res = stemmer.stemWord(nw) or nw
            stem_cache[nw] = res
        return res

    print("1/3 Measuring Indic normalization, stop-word removal, and Snowball stemming on clean words...")
    norm_counter = Counter()
    nostop_counter = Counter()
    stem_counter = Counter()

    with open(CLEAN_WORDS_IN, "r", encoding="utf-8") as f:
        for line in f:
            toks = line.split()
            if not toks:
                continue
            for w in toks:
                nw = get_norm(w)
                norm_counter[nw] += 1
                if nw not in HINDI_STOPWORDS:
                    nostop_counter[nw] += 1
                    st = get_stem(nw)
                    if len(st) >= 2:
                        stem_counter[st] += 1

    print("2/3 Building sentence-aligned NLP-ready corpus (hindi_nlp_ready.txt) & bigram collocations...")
    bigram_counter = Counter()
    nlp_sentences = 0
    sample_lines = []

    with open(SENTENCES_IN, "r", encoding="utf-8") as fin, open(
        NLP_READY_OUT, "w", encoding="utf-8", newline="\n"
    ) as fout:
        for line in fin:
            raw_words = DEVA_WORD_RE.findall(line)
            if not raw_words:
                continue
            stems = []
            for w in raw_words:
                nw = get_norm(w)
                if nw in HINDI_STOPWORDS:
                    continue
                st = get_stem(nw)
                if len(st) >= 2:
                    stems.append(st)
            if len(stems) >= 2:
                out_line = " ".join(stems)
                fout.write(out_line + "\n")
                nlp_sentences += 1
                if len(sample_lines) < 50:
                    sample_lines.append(out_line)
                for a, b in zip(stems, stems[1:]):
                    if a != b:
                        bigram_counter[(a, b)] += 1

    SAMPLE_OUT.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_OUT.write_text("\n".join(sample_lines) + "\n", encoding="utf-8")

    # Load Phase-1 raw/clean metrics for full stage-by-stage comparison
    phase1 = json.loads(Path("results/lexical_stats.json").read_text(encoding="utf-8"))
    raw_m = {
        "total_tokens": phase1["raw"]["total_tokens"],
        "total_types": phase1["raw"]["total_types"],
        "ttr": phase1["raw"]["ttr"],
        "hapax_count": phase1["raw"]["hapax_count"],
        "hapax_pct": phase1["raw"]["hapax_pct"],
        "cov50": phase1["raw"]["coverage"]["50"]["types_needed"],
        "cov90": phase1["raw"]["coverage"]["90"]["types_needed"],
        "cov95": phase1["raw"]["coverage"]["95"]["types_needed"],
    }
    clean_m = {
        "total_tokens": phase1["clean"]["total_tokens"],
        "total_types": phase1["clean"]["total_types"],
        "ttr": phase1["clean"]["ttr"],
        "hapax_count": phase1["clean"]["hapax_count"],
        "hapax_pct": phase1["clean"]["hapax_pct"],
        "cov50": phase1["clean"]["coverage"]["50"]["types_needed"],
        "cov90": phase1["clean"]["coverage"]["90"]["types_needed"],
        "cov95": phase1["clean"]["coverage"]["95"]["types_needed"],
    }
    norm_m = compute_metrics(norm_counter)
    nostop_m = compute_metrics(nostop_counter)
    stem_m = compute_metrics(stem_counter)

    payload = {
        "nlp_ready_sentences": nlp_sentences,
        "stopword_count": len(HINDI_STOPWORDS),
        "stages": {
            "raw": raw_m,
            "regex_clean": clean_m,
            "indic_normalized": norm_m,
            "stopword_filtered": nostop_m,
            "snowball_stemmed": stem_m,
        },
        "top_20_bigrams": [
            {"bigram": f"{a} {b}", "freq": f} for (a, b), f in bigram_counter.most_common(20)
        ],
    }
    RESULTS_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("3/3 Plotting lexical NLP compression chart...")
    sns.set_style("whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8))

    stage_labels = ["Raw\nTokens", "Regex\nClean", "Indic\nNorm", "Stop-Words\nRemoved", "Snowball\nStemmed"]
    stage_objs = [raw_m, clean_m, norm_m, nostop_m, stem_m]
    v_k = [s["total_types"] / 1000.0 for s in stage_objs]
    hapax_k = [s["hapax_count"] / 1000.0 for s in stage_objs]

    x = np.arange(len(stage_labels))
    w = 0.36
    b1 = axes[0].bar(x - w / 2, v_k, width=w, label="Unique Types V (k)", color="#1e3a8a", edgecolor="black", linewidth=0.6)
    b2 = axes[0].bar(x + w / 2, hapax_k, width=w, label="Hapax Legomena (k)", color="#dc2626", alpha=0.82, edgecolor="black", linewidth=0.6)
    axes[0].set_title("Vocabulary & Hapax Collapse Across Cleaning Stages", fontweight="bold")
    axes[0].set_xticks(x, stage_labels, fontsize=9)
    axes[0].set_ylabel("Count (Thousands)")
    axes[0].legend(fontsize=9)
    axes[0].grid(axis="y", alpha=0.35)
    for bar in b1:
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 6, f"{h:.0f}k", ha="center", va="bottom", fontsize=8, fontweight="bold")
    for bar in b2:
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 6, f"{h:.0f}k", ha="center", va="bottom", fontsize=8)

    # Panel 2: Coverage 90% vocabulary reduction across stages (bar chart in thousands)
    cov90_k = [s["cov90"] / 1000.0 for s in stage_objs]
    bars = axes[1].bar(x, cov90_k, color=["#64748b", "#2563eb", "#0284c7", "#0d9488", "#16a34a"], edgecolor="black", linewidth=0.6)
    axes[1].set_title("90%-Coverage Vocabulary Size Across Stages", fontweight="bold")
    axes[1].set_xticks(x, stage_labels, fontsize=9)
    axes[1].set_ylabel("Types Needed for 90% Coverage (Thousands)")
    axes[1].grid(axis="y", alpha=0.35)
    for bar in bars:
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.4, f"{h:.1f}k", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    plt.savefig(PLOT_OUT, dpi=220)
    plt.close(fig)

    print("\n=== LEXICAL NLP PIPELINE SUMMARY ===")
    for name, st in payload["stages"].items():
        print(
            f"  {name:18s} | N={st['total_tokens']:>10,d} | V={st['total_types']:>7,d} | "
            f"TTR={st['ttr']:.5f} | Hapax={st['hapax_count']:>7,d} ({st['hapax_pct']:5.2f}%) | 90%-cov={st['cov90']:>6,d}"
        )
    print(f"NLP-ready sentences written: {nlp_sentences:,} -> {NLP_READY_OUT}")
    print("Top 10 Content Stems:", [(x["token"], x["freq"]) for x in stem_m["top_20"][:10]])
    print("Top 10 Bigrams:", [(x["bigram"], x["freq"]) for x in payload["top_20_bigrams"][:10]])


if __name__ == "__main__":
    main()
