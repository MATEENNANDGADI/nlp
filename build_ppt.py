"""Generate the 18-slide RVCE Phase 1 Review PowerPoint (Hindi_NLP_Phase1_Review.pptx)."""

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

RESULTS_DIR = Path("results")
PLOTS_DIR = Path("plots")
ASSETS_DIR = Path("assets")

NAVY = RGBColor(22, 46, 92)
BLUE = RGBColor(30, 64, 175)
CRIMSON = RGBColor(165, 28, 28)
TEAL = RGBColor(13, 148, 136)
SLATE = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)
BG_LIGHT = RGBColor(248, 250, 252)
BORDER = RGBColor(203, 213, 225)
WHITE = RGBColor(255, 255, 255)
RED_LIGHT = RGBColor(254, 242, 242)

GLOSSES = {
    "के": "of / 's (gen. obl.)",
    "में": "in / inside",
    "है": "is (sg. copula)",
    "की": "of / 's (gen. fem.)",
    "और": "and",
    "से": "from / by / with",
    "का": "of / 's (gen. masc.)",
    "को": "to / for",
    "हैं": "are (pl. copula)",
    "पर": "on / upon / but",
}


def load_data():
    manifest = json.loads((RESULTS_DIR / "ingestion_manifest.json").read_text(encoding="utf-8"))
    val = json.loads((RESULTS_DIR / "validation_stats.json").read_text(encoding="utf-8"))
    noise = json.loads((RESULTS_DIR / "noise_audit.json").read_text(encoding="utf-8"))
    lex = json.loads((RESULTS_DIR / "lexical_stats.json").read_text(encoding="utf-8"))
    lengths = json.loads((RESULTS_DIR / "length_stats.json").read_text(encoding="utf-8"))
    return manifest, val, noise, lex, lengths


def add_chrome(slide, title: str, slide_num: int, is_title_slide: bool = False):
    crest = ASSETS_DIR / "rvce_crest.png"
    if crest.exists():
        slide.shapes.add_picture(str(crest), Inches(0.45), Inches(0.22), width=Inches(0.62))

    tb = slide.shapes.add_textbox(Inches(1.15), Inches(0.25), Inches(4.5), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "RV College of Engineering®"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = NAVY

    if not is_title_slide:
        ttb = slide.shapes.add_textbox(Inches(5.6), Inches(0.22), Inches(7.2), Inches(0.55))
        ttf = ttb.text_frame
        tp = ttf.paragraphs[0]
        tp.alignment = PP_ALIGN.RIGHT
        tr = tp.add_run()
        tr.text = title
        tr.font.size = Pt(22)
        tr.font.bold = True
        tr.font.color.rgb = NAVY

        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.92), Inches(12.43), Inches(0.03))
        line.fill.solid()
        line.fill.fore_color.rgb = NAVY
        line.line.fill.background()

    # Footer
    fline = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(7.05), Inches(12.43), Inches(0.015))
    fline.fill.solid()
    fline.fill.fore_color.rgb = BORDER
    fline.line.fill.background()

    ft1 = slide.shapes.add_textbox(Inches(0.45), Inches(7.1), Inches(4.0), Inches(0.3))
    p1 = ft1.text_frame.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "Go, change the world"
    r1.font.size = Pt(9.5)
    r1.font.italic = True
    r1.font.color.rgb = MUTED

    ft2 = slide.shapes.add_textbox(Inches(11.8), Inches(7.1), Inches(1.08), Inches(0.3))
    p2 = ft2.text_frame.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    r2 = p2.add_run()
    r2.text = str(slide_num)
    r2.font.size = Pt(10)
    r2.font.bold = True
    r2.font.color.rgb = NAVY


def add_card(slide, left, top, width, height, heading, body_lines, accent=NAVY, fill=BG_LIGHT):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = BORDER
    box.line.width = Pt(1.0)
    box.adjustments[0] = 0.04

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.07))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.14), Inches(width - 0.32), Inches(height - 0.22))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = heading
    r.font.size = Pt(13.5)
    r.font.bold = True
    r.font.color.rgb = accent

    for line in body_lines:
        p2 = tf.add_paragraph()
        p2.space_before = Pt(4)
        r2 = p2.add_run()
        r2.text = line
        r2.font.size = Pt(11.2)
        r2.font.color.rgb = SLATE


def add_styled_table(slide, left, top, width, height, headers, rows, font_size=10.5, highlight_rows=None):
    highlight_rows = highlight_rows or set()
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for i, row in enumerate(rows):
        bg = RED_LIGHT if i in highlight_rows else (WHITE if i % 2 == 0 else BG_LIGHT)
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.size = Pt(font_size)
            p.font.color.rgb = CRIMSON if i in highlight_rows and j == len(row) - 1 else SLATE
            if i in highlight_rows and j == len(row) - 1:
                p.font.bold = True
    return tbl


def add_text_box(slide, left, top, width, height, text, size=12, bold=False, color=SLATE, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tf


def main():
    manifest, val, noise, lex, lengths = load_data()
    raw = lex["raw"]
    clean = lex["clean"]
    cmp_d = lex["comparison"]
    aud = noise["combined_audit"]["categories"]
    comb_val = val["combined"]
    sl = lengths["sentence_length_words"]
    cp = lengths["word_length_codepoints"]
    ak = lengths["word_length_aksharas"]
    ratio = lengths["codepoint_to_akshara_ratio"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: Title Slide
    s1 = prs.slides.add_slide(blank)
    add_chrome(s1, "", 1, is_title_slide=True)
    add_text_box(s1, 0.7, 1.15, 11.9, 0.4, "NLP Course Project  |  Phase 1 Review   •   5th Semester, RV College of Engineering®", 13, True, BLUE)
    add_text_box(s1, 0.7, 1.6, 11.9, 0.4, "Team: [ Member 1 – USN 1 ]  |  [ Member 2 – USN 2 ]  |  [ Member 3 – USN 3 ]  |  [ Member 4 – USN 4 ]", 11.5, False, SLATE)
    add_text_box(s1, 0.7, 2.35, 11.9, 1.0, "Statistical Analysis of a Multi-Corpus Hindi Dataset", 32, True, NAVY)
    add_text_box(s1, 0.7, 3.25, 11.9, 0.5, "हिन्दी (Devanagari)  —  Multi-Domain Cleaning, Segmentation, Zipf's Law & Akshara Analysis", 16, True, CRIMSON)
    add_card(
        s1, 0.7, 4.15, 11.9, 2.25,
        "Multi-Corpus Scope & Engineering Toolkit",
        [
            f"• Corpora ({manifest['total_docs']:,} docs, {comb_val['utf8_mb']} MB, {raw['total_tokens']/1e6:.2f}M raw tokens): Hindi Wikipedia + AI4Bharat Sangraha (verified/hin) + IndicCorp v2 (hi-1) + CFILT IITB En–Hi",
            "• Toolkit: Python 3.12 · HuggingFace Hub & PyArrow · Indic NLP Library (lang='hi') · regex (\\X) · NumPy / SciPy · Matplotlib / Seaborn",
            f"• Key Outcome: {abs(cmp_d['types_change_pct']):.1f}% spurious type reduction, {lengths['total_sentences']:,} clean sentences, and {ratio:.2f}× code-point-to-akshara measurement correction.",
        ],
        accent=NAVY,
    )

    # SLIDE 2: Problem Definition
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, "Problem Definition", 2)
    add_text_box(
        s2, 0.55, 1.12, 12.2, 0.8,
        "Hindi is the most widely spoken Indian language (600M+ speakers), yet single-source web text suffers from domain skew and heavy script/markup noise. Without multi-corpus profiling, vocabulary budgets, tokenizers, and context windows cannot be chosen reliably.",
        13, False, SLATE,
    )
    add_card(s2, 0.55, 2.05, 3.85, 3.3, "1. Noisy Multi-Domain Text", [
        "• Wiki markup (==, *), English words, numerals, and glued punctuation (है। ≠ है) splinter words into artificial types.",
        f"• {aud['attached_punctuation']['pct_of_raw_v']:.1f}% of raw types carry attached punctuation.",
    ], accent=CRIMSON)
    add_card(s2, 4.74, 2.05, 3.85, 3.3, "2. Domain Bias & Morphology", [
        "• Single sources skew NLP models (Wiki vs. News vs. Web vs. Formal UI/Parallel).",
        f"• Even after cleaning, {clean['hapax_pct']:.1f}% of Hindi types occur only once (hapax legomena).",
    ], accent=BLUE)
    add_card(s2, 8.93, 2.05, 3.85, 3.3, "3. Devanagari Script Complexity", [
        "• Matras, anusvara, nukta, and halant conjuncts cause one visual letter (akshara) to span multiple code points.",
        f"• Naive len() inflates Hindi word length by {ratio:.2f}×.",
    ], accent=TEAL)
    add_card(s2, 0.55, 5.6, 12.23, 1.15, "Research Gap Addressed", [
        "We unify four complementary Hindi domains, audit and clean noise in a reproducible pipeline, and measure Zipfian behavior, vocabulary coverage, sentence lengths, and grapheme-cluster akshara lengths before and after cleaning."
    ], accent=NAVY, fill=RED_LIGHT)

    # SLIDE 3: Introduction
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, "Introduction", 3)
    add_card(s3, 0.55, 1.2, 5.9, 1.2, "1. Multi-Corpus Imperative", ["Hindi spans encyclopedic, news, social web, and formal registers; blending 4 sources builds a balanced NLP baseline."], accent=NAVY)
    add_card(s3, 6.85, 1.2, 5.9, 1.2, "2. Corpus-First Design", ["Every tokenizer (BPE/SentencePiece), LM, and IR system relies on empirical word, coverage, and length distributions."], accent=BLUE)
    add_card(s3, 0.55, 2.65, 5.9, 1.2, "3. Statistical Laws", ["Zipf's law, Type-Token Ratio (TTR), and hapax legomena quantify vocabulary growth and OOV pressure."], accent=TEAL)
    add_card(s3, 6.85, 2.65, 5.9, 1.2, "4. Our Contribution", [f"Ingest {manifest['total_docs']:,} documents across 4 corpora, run a 4-category noise audit, and build a dual-output cleaning & profiling pipeline."], accent=CRIMSON)
    add_card(s3, 0.55, 4.25, 12.2, 2.3, "Why Profile Before Modeling?", [
        "   [1] Raw Multi-Corpus Text (noisy markup, mixed scripts)   →   [2] Dual Cleaning (Devanagari letters vs. sentence markers)",
        f"   →   [3] Empirical Statistics (N={clean['total_tokens']/1e6:.2f}M, V={clean['total_types']/1e3:.1f}k, TTR={clean['ttr']:.4f}, Zipf α={clean['zipf_alpha']:.2f})   →   [4] Informed BPE/SentencePiece & Sequence Budgets",
    ], accent=NAVY)

    # SLIDE 4: Literature Review
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, "Literature Review", 4)
    add_styled_table(
        s4, 0.55, 1.25, 12.23, 5.3,
        ["Sl.", "Paper / Standard", "Author / Year", "Key Finding / Limitation", "How Our Hindi Project Addresses It"],
        [
            ["1", "Human Behavior & Principle of Least Effort", "Zipf (1949)", "Word frequency ∝ 1/rank^α; originally demonstrated mainly on English.", f"Verify Zipf's law on {clean['total_tokens']/1e6:.2f}M clean multi-corpus Hindi tokens (α ≈ {clean['zipf_alpha']:.2f})."],
            ["2", "AI4Bharat IndicNLP Library & IITB En-Hi", "Kunchukuttan et al. (2018, 2020)", "Rule-based sentence splitters misclassify abbreviations (डॉ., ई.पू., रु.).", "Protect 23 Hindi/English abbreviations via longest-first placeholders before lang='hi' split."],
            ["3", "IndicLLMSuite (Sangraha) & IndicCorp v2", "Kakwani et al. (2020); Khan et al. (2024)", "Large-scale Indic corpora exist, but single splits still contain markup & mixed noise.", "Blend Wikipedia + Sangraha + IndicCorp v2 + IITB En-Hi; audit & clean per domain."],
            ["4", "Unicode Standard Annex #29", "Unicode Consortium", "len() counts UTF-32 code points rather than user-perceived Devanagari aksharas.", f"Count extended grapheme clusters via regex \\X across all {clean['total_types']:,} types ({ratio:.2f}× gap)."],
        ],
        font_size=10.5,
    )

    # SLIDE 5: Objectives
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, "Objectives", 5)
    add_text_box(s5, 0.55, 1.08, 12.2, 0.4, "Build a reproducible multi-corpus pipeline that cleans Hindi text and quantifies how preprocessing reshapes corpus statistics.", 13, True, BLUE)
    objs = [
        ("1. Acquire", f"Merge {manifest['total_docs']:,} Hindi docs ({comb_val['utf8_mb']} MB) from Wikipedia, Sangraha, IndicCorp v2, and IITB En-Hi."),
        ("2. Audit & Clean", "Quantify 4 noise types; strip URLs/Latin/digits; preserve U+0900–097F + ZWJ/ZWNJ in dual files."),
        ("3. Segment", "Split cleaned text into sentences using Indic NLP (lang='hi') with abbreviation masking."),
        ("4. Model Statistics", "Compute N, V, TTR, hapax legomena, Zipf slope α, and 10%–99% coverage thresholds."),
        ("5. Measure Length", "Profile sentence length (words) and word length in code points vs. visual aksharas (\\X)."),
        ("6. Interpret", "Compare all 4 domains and derive BPE/SentencePiece and context-window recommendations."),
    ]
    for idx, (oh, ob) in enumerate(objs):
        col = idx % 3
        row = idx // 3
        add_card(s5, 0.55 + col * 4.18, 1.7 + row * 2.55, 3.9, 2.25, oh, [ob], accent=CRIMSON if idx in (1, 4) else NAVY)

    # SLIDE 6: Dataset & Tools
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, "Dataset & Tools", 6)
    add_card(s6, 0.55, 1.15, 5.7, 2.65, f"Multi-Corpus Hindi Dataset ({manifest['total_docs']:,} Docs)", [
        f"• Hindi Wikipedia (Local): 10,000 articles (Encyclopedic)",
        f"• AI4Bharat Sangraha (verified/hin): 10,000 docs (Curated Web)",
        f"• AI4Bharat IndicCorp v2 (hi-1): 25,000 paragraphs (News/Web)",
        f"• CFILT IITB En-Hi (hi side): 5,000 grouped docs (50k parallel sents)",
        f"• Unified Raw File: {comb_val['utf8_mb']} MB | {comb_val['lines']:,} lines | {raw['total_tokens']:,} tokens",
    ], accent=NAVY)
    add_styled_table(
        s6, 6.5, 1.15, 6.3, 2.65,
        ["Layer", "Tool / Library", "Role"],
        [
            ["Ingestion", "huggingface_hub, pyarrow, requests", "Stream & cache 4 corpora"],
            ["Validation", "Python UTF-8 / file, wc, dos2unix, iconv", "Strict UTF-8 & LF checks"],
            ["Hindi NLP", "indic-nlp-library (0.92), regex (\\X)", "Sentence split & aksharas"],
            ["Stats & Viz", "Counter, NumPy, SciPy, Matplotlib, Seaborn", "Metrics & high-DPI plots"],
        ],
        font_size=10,
    )
    if (PLOTS_DIR / "fig5_corpus_comparison.png").exists():
        s6.shapes.add_picture(str(PLOTS_DIR / "fig5_corpus_comparison.png"), Inches(1.85), Inches(3.94), height=Inches(3.0))

    # SLIDE 7: Methodology
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, "Methodology", 7)
    if (PLOTS_DIR / "fig0_architecture.png").exists():
        s7.shapes.add_picture(str(PLOTS_DIR / "fig0_architecture.png"), Inches(0.55), Inches(1.15), width=Inches(12.23))
    add_card(s7, 0.55, 5.05, 12.23, 1.75, "Dual-Track Output Design", [
        "• Track A (Word-Level Profiling): Reads hindi_clean_words.txt (Devanagari letters + ZWJ/ZWNJ only) → computes N, V, TTR, hapax, Zipf curve, coverage thresholds, and \\X akshara lengths.",
        "• Track B (Sentence Segmentation): Reads hindi_clean_for_sentences.txt (keeps ।, ॥, ., ?, !, |) → masks 23 abbreviations → Indic NLP lang='hi' split → filters ≥ 2 words → length stats.",
    ], accent=BLUE)

    # SLIDE 8: Noise Audit & Cleaning Pipeline
    s8 = prs.slides.add_slide(blank)
    add_chrome(s8, "Noise Audit & Cleaning Pipeline", 8)
    add_styled_table(
        s8, 0.55, 1.2, 12.23, 2.65,
        ["Noise Category", "Affected Raw Types", "% of Raw V", "Representative Examples", "Action Taken"],
        [
            ["Attached Punctuation", f"{aud['attached_punctuation']['affected_types']:,}", f"{aud['attached_punctuation']['pct_of_raw_v']:.2f}%", "है।, हैं।, है,, था।, है.", "Stripped in word file; kept in sentence file"],
            ["English / Latin Letters", f"{aud['english_latin']['affected_types']:,}", f"{aud['english_latin']['pct_of_raw_v']:.2f}%", "of, the, and, s, in, ISBN", "Removed completely"],
            ["Digits / Numerals", f"{aud['digits_numerals']['affected_types']:,}", f"{aud['digits_numerals']['pct_of_raw_v']:.2f}%", "1, 2, 10, 3, 5 & Devanagari ०–९", "Removed in word file"],
            ["ZWJ / ZWNJ Joiners", f"{aud['zwj_zwnj']['affected_types']:,}", f"{aud['zwj_zwnj']['pct_of_raw_v']:.2f}%", "सन्‌, राज्‍य, उन्‍होंने, दिल्‍ली", "Preserved (valid Devanagari conjuncts)"],
        ],
        font_size=10.5, highlight_rows={0},
    )
    add_card(s8, 0.55, 4.15, 12.23, 2.55, "Single-Pass Regex Cleaning Pipeline", [
        "1. URL & E-mail Removal: Strip https?://..., www...., and user@domain tokens.",
        "2. Sentence-Preserving Output: Keep U+0900–U+097F (includes danda । and ॥), ZWJ/ZWNJ (U+200C–U+200D), whitespace, and . ? ! |",
        "3. Word-Only Output: Keep strictly Devanagari letters/matras (U+0901–U+0963, U+0971–U+097F) + ZWJ/ZWNJ; strip numerals ०–९ (U+0966–096F) & danda.",
        f"4. Whitespace Normalization: Collapse multi-spaces → {clean['total_tokens']:,} clean tokens across {clean['total_types']:,} unique types.",
    ], accent=NAVY)

    # SLIDE 9: Before vs After Cleaning
    s9 = prs.slides.add_slide(blank)
    add_chrome(s9, "Before vs After Cleaning", 9)
    add_styled_table(
        s9, 0.55, 1.25, 12.23, 4.1,
        ["Corpus Metric", "Raw Corpus", "Clean Corpus", "Change (%)"],
        [
            ["Total Tokens (N)", f"{raw['total_tokens']:,}", f"{clean['total_tokens']:,}", f"{cmp_d['tokens_change_pct']:+.2f}%"],
            ["Total Unique Types (V)", f"{raw['total_types']:,}", f"{clean['total_types']:,}", f"{cmp_d['types_change_pct']:+.2f}%"],
            ["Type-Token Ratio (TTR = V/N)", f"{raw['ttr']:.6f}", f"{clean['ttr']:.6f}", f"{cmp_d['ttr_change_pct']:+.2f}%"],
            ["Hapax Legomena (f = 1)", f"{raw['hapax_count']:,} ({raw['hapax_pct']:.2f}%)", f"{clean['hapax_count']:,} ({clean['hapax_pct']:.2f}%)", f"{cmp_d['hapax_change_pct']:+.2f}%"],
            ["Types for 50% Coverage", f"{raw['coverage']['50']['types_needed']:,}", f"{clean['coverage']['50']['types_needed']:,}", f"{cmp_d['cov50_change_pct']:+.2f}%"],
            ["Types for 90% Coverage", f"{raw['coverage']['90']['types_needed']:,}", f"{clean['coverage']['90']['types_needed']:,}", f"{cmp_d['cov90_change_pct']:+.2f}%"],
            ["Types for 95% Coverage", f"{raw['coverage']['95']['types_needed']:,}", f"{clean['coverage']['95']['types_needed']:,}", f"{cmp_d['cov95_change_pct']:+.2f}%"],
        ],
        font_size=11.5, highlight_rows={1, 2, 5, 6},
    )
    add_card(s9, 0.55, 5.55, 12.23, 1.2, "Key Reduction Insight", [
        f"Removing just {abs(cmp_d['tokens_change_pct']):.2f}% of running tokens eliminated {abs(cmp_d['types_change_pct']):.2f}% of unique types ({cmp_d['types_removed']:,} spurious forms removed) and cut the 90%-coverage vocabulary by {abs(cmp_d['cov90_change_pct']):.2f}%!"
    ], accent=CRIMSON, fill=RED_LIGHT)

    # SLIDE 10: Zipf's Law
    s10 = prs.slides.add_slide(blank)
    add_chrome(s10, "Zipf's Law", 10)
    s10.shapes.add_picture(str(PLOTS_DIR / "fig1_zipf.png"), Inches(0.55), Inches(1.2), width=Inches(7.3))
    add_card(s10, 8.1, 1.2, 4.68, 1.65, "1. Function Words Dominate", [
        f"Top types के ({clean['top_25'][0]['freq']:,}), में ({clean['top_25'][1]['freq']:,}), and है ({clean['top_25'][2]['freq']:,}) account for >10% of all running tokens."
    ], accent=NAVY)
    add_card(s10, 8.1, 3.05, 4.68, 1.65, "2. Heavy Long Tail", [
        f"{clean['hapax_count']:,} types ({clean['hapax_pct']:.2f}%) are hapax legomena occurring exactly once across 10.91M tokens."
    ], accent=BLUE)
    add_card(s10, 8.1, 4.9, 4.68, 1.65, "3. Zipf Power-Law Decay", [
        f"Log-log rank-frequency curve follows f(r) ∝ 1/r^α (fitted α ≈ {clean['zipf_alpha']:.2f}) with stepped finite-sample plateau at f = 1–3."
    ], accent=CRIMSON)

    # SLIDE 11: Most Frequent Hindi Words
    s11 = prs.slides.add_slide(blank)
    add_chrome(s11, "Most Frequent Hindi Words", 11)
    top_rows = []
    for i in range(10):
        rt, ct = raw["top_25"][i], clean["top_25"][i]
        top_rows.append([str(i + 1), rt["token"], f"{rt['freq']:,}", ct["token"], GLOSSES.get(ct["token"], ""), f"{ct['freq']:,}"])
    add_styled_table(
        s11, 0.55, 1.2, 7.6, 5.45,
        ["Rank", "Raw", "Raw Freq", "Clean", "Gloss", "Clean Freq"],
        top_rows, font_size=10.2, highlight_rows={2, 7},
    )
    add_card(s11, 8.4, 1.2, 4.38, 1.65, "1. Closed-Class Dominance", ["All top-10 clean words are postpositions (के, में, की, से, का, को, पर), auxiliaries (है, हैं), and conjunctions (और)."], accent=NAVY)
    add_card(s11, 8.4, 3.05, 4.38, 1.75, "2. Cleaning Effect (+228% on है)", ["Raw rank 8 was 'है।' (158,820); Wiki '==' (60,600) & '*' (55,787) polluted top 25. Merging 'है।'/'है,' raised 'है' from 99,080 (rank 11) to 325,117 (rank 3)."], accent=CRIMSON)
    add_card(s11, 8.4, 5.0, 4.38, 1.65, "3. Empirical Stop-Word List", ["Provides a data-driven Hindi stop-word vocabulary for BM25 retrieval, TF-IDF, and topic modeling."], accent=TEAL)

    # SLIDE 12: Vocabulary Coverage
    s12 = prs.slides.add_slide(blank)
    add_chrome(s12, "Vocabulary Coverage", 12)
    s12.shapes.add_picture(str(PLOTS_DIR / "fig2_coverage.png"), Inches(0.55), Inches(1.2), width=Inches(7.3))
    add_card(s12, 8.1, 1.2, 4.68, 1.35, "50% Coverage", [f"{clean['coverage']['50']['types_needed']:,} types ({clean['coverage']['50']['pct_of_types']:.3f}% of V) cover half of all running tokens."], accent=BLUE)
    add_card(s12, 8.1, 2.7, 4.68, 1.35, "90% Coverage", [f"{clean['coverage']['90']['types_needed']:,} types ({clean['coverage']['90']['pct_of_types']:.2f}% of V) — down 60.96% after cleaning."], accent=CRIMSON)
    add_card(s12, 8.1, 4.2, 4.68, 1.35, "95% & 99% Coverage", [f"95%: {clean['coverage']['95']['types_needed']:,} types | 99%: {clean['coverage']['99']['types_needed']:,} types (64.6% of V)."], accent=NAVY)
    add_card(s12, 8.1, 5.7, 4.68, 1.05, "Modeling Takeaway", ["Reaching 99% coverage needs ~200k words → BPE/SentencePiece subwords are mandatory."], accent=TEAL, fill=RED_LIGHT)

    # SLIDE 13: Sentence Segmentation
    s13 = prs.slides.add_slide(blank)
    add_chrome(s13, "Sentence Segmentation", 13)
    add_card(s13, 0.55, 1.25, 2.8, 1.65, "1. Paragraph Input", ["hindi_clean_for_sentences.txt preserving ।, ॥, ., ?, !, |"], accent=NAVY)
    add_card(s13, 3.65, 1.25, 2.8, 1.65, "2. Protect Abbrevs", ["Mask 23 tokens (डॉ., श्री., ई.पू., रु.) → __ABBRn__"], accent=CRIMSON)
    add_card(s13, 6.75, 1.25, 2.8, 1.65, "3. Indic NLP Split", ["sentence_split(text, lang='hi') handles danda & period rules"], accent=BLUE)
    add_card(s13, 9.85, 1.25, 2.93, 1.65, "4. Restore & Filter", ["Restore abbreviations; keep sentences with ≥ 2 Devanagari words"], accent=TEAL)
    add_card(s13, 0.55, 3.25, 12.23, 1.15, f"Result: {lengths['total_sentences']:,} Clean Segmented Hindi Sentences", [
        f"Average ~{lengths['total_sentences']/manifest['total_docs']:.1f} sentences per document across Wikipedia, Sangraha, IndicCorp v2, and IITB En-Hi."
    ], accent=NAVY)
    sample_1 = lengths["sample_sentences"][0] if lengths["sample_sentences"] else ""
    sample_2 = lengths["sample_sentences"][1] if len(lengths["sample_sentences"]) > 1 else ""
    add_card(s13, 0.55, 4.65, 12.23, 2.1, "Representative Segmented Output (One Sentence per Line)", [
        f"• {sample_1}",
        f"• {sample_2}",
        "Why protect abbreviations? Without masking, tokens like 'डॉ. राजेन्द्र प्रसाद' or 'ई.पू.' split erroneously at internal periods.",
    ], accent=CRIMSON, fill=RED_LIGHT)

    # SLIDE 14: Sentence & Word Length
    s14 = prs.slides.add_slide(blank)
    add_chrome(s14, "Sentence & Word Length", 14)
    s14.shapes.add_picture(str(PLOTS_DIR / "fig3_sentence_length.png"), Inches(0.55), Inches(1.18), width=Inches(6.0))
    s14.shapes.add_picture(str(PLOTS_DIR / "fig4_word_length.png"), Inches(6.78), Inches(1.18), width=Inches(6.0))
    add_card(s14, 0.55, 5.55, 12.23, 1.3, "Summary Distribution Metrics", [
        f"• Sentence Length (Words): Mean {sl['mean']:.2f}  ·  Median {sl['median']:.1f}  ·  Mode {sl['mode']}  ·  σ {sl['std']:.2f}  ·  Max {sl['max']:,}  ·  95th pct = {sl['p95']:.0f} words",
        f"• Word Length: Code Points mean {cp['mean']:.2f} (med {cp['median']:.0f}, p95={cp['p95']:.0f})  vs.  Visual Aksharas (\\X) mean {ak['mean']:.2f} (med {ak['median']:.0f}, p95={ak['p95']:.0f})",
    ], accent=NAVY)

    # SLIDE 15: Code Points vs Aksharas
    s15 = prs.slides.add_slide(blank)
    add_chrome(s15, "Code Points vs Aksharas", 15)
    s15.shapes.add_picture(str(PLOTS_DIR / "fig0_akshara_diagram.png"), Inches(0.85), Inches(1.18), width=Inches(11.6))
    add_card(s15, 0.55, 4.25, 3.85, 2.4, "1. Over-Counting (1.91×)", [
        f"Average Hindi type spans {cp['mean']:.2f} Unicode code points vs. only {ak['mean']:.2f} visual aksharas (e.g., प्रौद्योगिकी = 12 code points → 4 aksharas)."
    ], accent=CRIMSON)
    add_card(s15, 4.74, 4.25, 3.85, 2.4, "2. Right Linguistic Unit", [
        "Aksharas (UAX #29 \\X) match what Hindi readers actually perceive and should be used for syllable/readability features."
    ], accent=NAVY)
    add_card(s15, 8.93, 4.25, 3.85, 2.4, "3. Tokenizer & Byte Impact", [
        "Byte/char models see ~1.9× more tokens than aksharas, and UTF-8 encodes each Devanagari code point in 3 bytes."
    ], accent=BLUE)

    # SLIDE 16: Key Findings & Implications
    s16 = prs.slides.add_slide(blank)
    add_chrome(s16, "Key Findings & Implications", 16)
    findings = [
        ("49.0% Type Purge", f"Cleaning removed only {abs(cmp_d['tokens_change_pct']):.2f}% of tokens yet eliminated {cmp_d['types_removed']:,} spurious types."),
        ("Multi-Corpus Balance", "Wikipedia had 50.1% punct+Latin type noise vs. 31.4% in IndicCorp v2; blending prevents domain bias."),
        ("Zipfian Tail (58.4%)", f"Fitted α ≈ {clean['zipf_alpha']:.2f}; 180,024 hapax types make closed word vocabularies infeasible → use BPE/SentencePiece."),
        ("Analytical Sentences", f"Hindi averages {sl['mean']:.2f} words/sentence (p95={sl['p95']:.0f}) due to separate postpositions (के, में, से, को)."),
        ("Akshara ≠ Code Point", f"Naive len() overestimates word length by {ratio:.2f}×; use UAX #29 grapheme clusters (\\X)."),
        ("Dual-File Hygiene", "Separate clean_words.txt and clean_for_sentences.txt preserve both token purity and sentence boundaries."),
    ]
    for idx, (fh, fb) in enumerate(findings):
        col, row = idx % 3, idx // 3
        add_card(s16, 0.55 + col * 4.18, 1.3 + row * 2.75, 3.9, 2.45, fh, [fb], accent=CRIMSON if idx in (0, 4) else NAVY)

    # SLIDE 17: Conclusion
    s17 = prs.slides.add_slide(blank)
    add_chrome(s17, "Conclusion", 17)
    add_card(s17, 0.55, 1.35, 3.85, 5.2, "What We Did", [
        f"• Unified {manifest['total_docs']:,} docs from 4 Hindi corpora (Wikipedia, Sangraha, IndicCorp v2, IITB En-Hi)",
        f"• Audited 4 noise types across {raw['total_types']:,} raw types",
        "• Built dual-output regex cleaning pipeline",
        f"• Segmented {lengths['total_sentences']:,} sentences with Indic NLP (lang='hi')",
        "• Computed Zipf, coverage, and code-point vs. akshara stats",
    ], accent=NAVY)
    add_card(s17, 4.74, 1.35, 3.85, 5.2, "Why It Matters", [
        f"• Cleaner dictionary: −{abs(cmp_d['types_change_pct']):.1f}% unique types",
        f"• 90% coverage vocab shrunk by {abs(cmp_d['cov90_change_pct']):.1f}%",
        "• Eliminated Wiki markup & glued punctuation artifacts",
        "• Quantified empirical Hindi stop-words & subword need",
        f"• Proved {ratio:.2f}× grapheme-cluster discrepancy",
    ], accent=BLUE)
    add_card(s17, 8.93, 1.35, 3.85, 5.2, "Next Steps (Phase 2)", [
        "• Train & benchmark BPE, WordPiece, and SentencePiece (8k–64k)",
        "• Apply Hindi lemmatization to measure hapax collapse",
        "• Fit parametric Zipf–Mandelbrot & Heaps' law per domain",
        "• Train Kneser-Ney n-gram & transformer LM baselines",
        "• Add MinHash/LSH deduplication across merged corpora",
    ], accent=CRIMSON)

    # SLIDE 18: References
    s18 = prs.slides.add_slide(blank)
    add_chrome(s18, "References", 18)
    refs = [
        "1. Zipf, G. K. (1949). Human Behavior and the Principle of Least Effort. Addison-Wesley.",
        "2. Khan, M. S. U. H., et al. (2024). IndicLLMSuite: A Blueprint for Creating Pre-training and Fine-Tuning Datasets for Indian Languages. ACL 2024 (Sangraha).",
        "3. Kakwani, D., et al. (2020). IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual LMs for Indian Languages. Findings of EMNLP 2020.",
        "4. Kunchukuttan, A., Mehta, P., & Bhattacharyya, P. (2018). The IIT Bombay English–Hindi Parallel Corpus. LREC 2018.",
        "5. Kunchukuttan, A. The IndicNLP Library. https://github.com/anoopkunchukuttan/indic_nlp_library",
        "6. Unicode Consortium. Unicode Standard Annex #29: Unicode Text Segmentation (Extended Grapheme Clusters). https://unicode.org/reports/tr29/",
        "7. Jurafsky, D., & Martin, J. H. (2024). Speech and Language Processing (3rd ed. draft). Stanford University.",
        "8. Kudo, T., & Richardson, J. (2018). SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer. EMNLP 2018.",
    ]
    tf18 = add_text_box(s18, 0.65, 1.2, 12.0, 5.6, refs[0], 13, False, SLATE)
    for rtxt in refs[1:]:
        p = tf18.add_paragraph()
        p.space_before = Pt(12)
        run = p.add_run()
        run.text = rtxt
        run.font.size = Pt(13)
        run.font.color.rgb = SLATE

    out_pptx = Path("Hindi_NLP_Phase1_Review.pptx")
    prs.save(out_pptx)
    print(f"Saved 18-slide PPTX: {out_pptx}")


if __name__ == "__main__":
    main()
