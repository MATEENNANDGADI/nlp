"""Generate 2x2 diagnostic plots, individual high-DPI panels, and multi-corpus comparison chart."""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

RESULTS_DIR = Path("results")
PLOTS_DIR = Path("plots")


def plot_zipf(ax, sorted_freqs: np.ndarray, zipf_alpha: float):
    ranks = np.arange(1, len(sorted_freqs) + 1)
    # Downsample logarithmically after rank 2000 for crisp vector/raster plotting
    if len(ranks) > 5000:
        head_idx = np.arange(0, 2000)
        tail_idx = np.unique(
            np.geomspace(2000, len(ranks) - 1, num=3000, dtype=np.int64)
        )
        idx = np.concatenate([head_idx, tail_idx])
    else:
        idx = np.arange(len(ranks))

    ax.loglog(ranks[idx], sorted_freqs[idx], color="#1f77b4", linewidth=2.0, label=f"Empirical (alpha ≈ {zipf_alpha:.2f})")
    ax.set_title("1. Zipf's Law (Clean Multi-Corpus Hindi)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Log(Rank)")
    ax.set_ylabel("Log(Frequency)")
    ax.grid(True, which="major", linestyle="-", alpha=0.4)
    ax.legend(loc="upper right", fontsize=9)


def plot_coverage(ax, sorted_freqs: np.ndarray, cov_dict: dict):
    cum_pct = np.cumsum(sorted_freqs) / sorted_freqs.sum() * 100.0
    ranks = np.arange(1, len(sorted_freqs) + 1)
    if len(ranks) > 5000:
        head_idx = np.arange(0, 1000)
        tail_idx = np.unique(
            np.geomspace(1000, len(ranks) - 1, num=3000, dtype=np.int64)
        )
        idx = np.concatenate([head_idx, tail_idx])
    else:
        idx = np.arange(len(ranks))

    ax.semilogx(ranks[idx], cum_pct[idx], color="#2ca02c", linewidth=2.2)

    markers = [
        (50, cov_dict["50"]["types_needed"], "#f59e0b"),
        (90, cov_dict["90"]["types_needed"], "#ef4444"),
        (95, cov_dict["95"]["types_needed"], "#8b5cf6"),
    ]
    for pct, x_val, col in markers:
        ax.axhline(pct, color=col, linestyle="--", alpha=0.55, linewidth=1.1)
        ax.axvline(x_val, color=col, linestyle="--", alpha=0.55, linewidth=1.1)
        ax.scatter([x_val], [pct], color=col, zorder=5, s=42, label=f"{pct}%: {x_val:,} types")

    ax.set_title("2. Corpus Coverage Curve (Log Scale)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Number of Unique Types (Log Scale)")
    ax.set_ylabel("Corpus Coverage (%)")
    ax.set_ylim(-3, 105)
    ax.grid(True, linestyle="-", alpha=0.4)
    ax.legend(loc="lower right", fontsize=8.5, framealpha=0.95)


def plot_sentence_lengths(ax, sent_arr: np.ndarray, sent_summary: dict):
    p99 = int(np.ceil(sent_summary["p99"]))
    clipped = sent_arr[sent_arr <= p99]
    bins = np.arange(1.5, p99 + 1.5, 1.0)
    ax.hist(clipped, bins=bins, color="#f97316", edgecolor="black", linewidth=0.6, alpha=0.88)
    ax.axvline(sent_summary["mean"], color="#dc2626", linestyle="--", linewidth=1.6, label=f"Mean: {sent_summary['mean']:.1f}")
    ax.axvline(sent_summary["median"], color="#1d4ed8", linestyle="-.", linewidth=1.6, label=f"Median: {sent_summary['median']:.1f}")
    ax.set_title("3. Sentence Length Distribution (<= 99th Percentile)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Words per Sentence")
    ax.set_ylabel("Number of Sentences")
    ax.grid(True, axis="y", linestyle="-", alpha=0.4)
    ax.legend(loc="upper right", fontsize=9)


def plot_word_lengths(ax, cp_arr: np.ndarray, ak_arr: np.ndarray):
    max_x = 25
    bins = np.arange(0.5, max_x + 1.5, 1.0)
    ax.hist(cp_arr[cp_arr <= max_x], bins=bins, color="#a78bfa", edgecolor="black", linewidth=0.5, alpha=0.65, label="Unicode Code Points")
    ax.hist(ak_arr[ak_arr <= max_x], bins=bins, color="#22d3ee", edgecolor="black", linewidth=0.5, alpha=0.72, label="Visual Aksharas (\\X)")
    ax.set_title("4. Word Length: Unicode Code Points vs. Aksharas", fontsize=12, fontweight="bold")
    ax.set_xlabel("Length")
    ax.set_ylabel("Number of Unique Types")
    ax.set_xlim(0, max_x + 0.8)
    ax.grid(True, linestyle="-", alpha=0.4)
    ax.legend(loc="upper right", fontsize=9)


def plot_multi_corpus_comparison(out_path: Path, lexical: dict, noise: dict):
    sources = lexical["sources"]
    keys = ["wikipedia", "sangraha", "indiccorp", "iitb"]
    labels = ["Wikipedia\n(Encyclopedic)", "Sangraha\n(Curated Web)", "IndicCorp v2\n(News & Web)", "IITB En-Hi\n(Parallel UI/Text)"]

    raw_ttrs = [sources[k]["raw"]["ttr"] for k in keys]
    clean_ttrs = [sources[k]["clean"]["ttr"] for k in keys]
    clean_tokens_m = [sources[k]["clean"]["total_tokens"] / 1e6 for k in keys]
    noise_pcts = [
        noise["source_audits"][k]["categories"]["attached_punctuation"]["pct_of_raw_v"]
        + noise["source_audits"][k]["categories"]["english_latin"]["pct_of_raw_v"]
        for k in keys
    ]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    x = np.arange(len(keys))
    w = 0.36

    axes[0].bar(x, clean_tokens_m, color=["#1e3a8a", "#2563eb", "#0d9488", "#d97706"], edgecolor="black", linewidth=0.6)
    axes[0].set_title("Clean Tokens by Corpus (Millions)", fontweight="bold")
    axes[0].set_xticks(x, labels, fontsize=8.5)
    axes[0].set_ylabel("Tokens (Millions)")
    axes[0].grid(axis="y", alpha=0.35)
    for i, v in enumerate(clean_tokens_m):
        axes[0].text(i, v + 0.05, f"{v:.2f}M", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    axes[1].bar(x - w / 2, raw_ttrs, width=w, label="Raw TTR", color="#94a3b8", edgecolor="black", linewidth=0.5)
    axes[1].bar(x + w / 2, clean_ttrs, width=w, label="Clean TTR", color="#2563eb", edgecolor="black", linewidth=0.5)
    axes[1].set_title("Type-Token Ratio (Raw vs. Clean)", fontweight="bold")
    axes[1].set_xticks(x, labels, fontsize=8.5)
    axes[1].set_ylabel("TTR (V / N)")
    axes[1].legend(fontsize=8.5)
    axes[1].grid(axis="y", alpha=0.35)

    axes[2].bar(x, noise_pcts, color="#dc2626", alpha=0.82, edgecolor="black", linewidth=0.6)
    axes[2].set_title("Raw Noise Index (Punct + Latin % of V)", fontweight="bold")
    axes[2].set_xticks(x, labels, fontsize=8.5)
    axes[2].set_ylabel("% of Raw Types")
    axes[2].grid(axis="y", alpha=0.35)
    for i, v in enumerate(noise_pcts):
        axes[2].text(i, v + 0.6, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close(fig)


def main():
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_style("whitegrid")

    lexical = json.loads((RESULTS_DIR / "lexical_stats.json").read_text(encoding="utf-8"))
    lengths = json.loads((RESULTS_DIR / "length_stats.json").read_text(encoding="utf-8"))
    noise = json.loads((RESULTS_DIR / "noise_audit.json").read_text(encoding="utf-8"))

    sorted_freqs = np.load(RESULTS_DIR / "clean_sorted_freqs.npy")
    sent_arr = np.load(RESULTS_DIR / "sentence_lengths.npy")
    cp_arr = np.load(RESULTS_DIR / "word_codepoints.npy")
    ak_arr = np.load(RESULTS_DIR / "word_aksharas.npy")

    zipf_alpha = lexical["clean"]["zipf_alpha"]
    cov_dict = lexical["clean"]["coverage"]
    sent_summary = lengths["sentence_length_words"]

    # 1. Combined 2x2 figure
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
    plot_zipf(axes[0, 0], sorted_freqs, zipf_alpha)
    plot_coverage(axes[0, 1], sorted_freqs, cov_dict)
    plot_sentence_lengths(axes[1, 0], sent_arr, sent_summary)
    plot_word_lengths(axes[1, 1], cp_arr, ak_arr)
    plt.tight_layout(pad=2.0)
    plt.savefig(PLOTS_DIR / "hindi_nlp_phase1_plots.png", dpi=240)
    plt.close(fig)

    # 2. Individual panels for slides & report
    for fname, fn in [
        ("fig1_zipf.png", lambda ax: plot_zipf(ax, sorted_freqs, zipf_alpha)),
        ("fig2_coverage.png", lambda ax: plot_coverage(ax, sorted_freqs, cov_dict)),
        ("fig3_sentence_length.png", lambda ax: plot_sentence_lengths(ax, sent_arr, sent_summary)),
        ("fig4_word_length.png", lambda ax: plot_word_lengths(ax, cp_arr, ak_arr)),
    ]:
        fig_i, ax_i = plt.subplots(figsize=(6.8, 4.8))
        fn(ax_i)
        plt.tight_layout()
        plt.savefig(PLOTS_DIR / fname, dpi=240)
        plt.close(fig_i)

    # 3. Multi-corpus comparison plot
    plot_multi_corpus_comparison(PLOTS_DIR / "fig5_corpus_comparison.png", lexical, noise)
    print(f"Saved all diagnostic plots in {PLOTS_DIR}/")


if __name__ == "__main__":
    main()
