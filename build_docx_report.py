"""Generate comprehensive, editable RVCE-style Hindi_NLP_Report.docx matching the PDF report 1-for-1."""

import json
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

RESULTS_DIR = Path("results")
PLOTS_DIR = Path("plots")
ASSETS_DIR = Path("assets")

NAVY = RGBColor(30, 58, 138)
CRIMSON = RGBColor(165, 28, 28)
DARK = RGBColor(17, 17, 17)
MUTED = RGBColor(71, 85, 105)

GLOSSES = {
    "के": "of / 's (genitive, obl./pl.)",
    "में": "in / inside (locative)",
    "है": "is (present copula, sg.)",
    "की": "of / 's (genitive, fem.)",
    "और": "and (conjunction)",
    "से": "from / by / with",
    "का": "of / 's (genitive, masc. sg.)",
    "को": "to / for (dative/acc.)",
    "हैं": "are (present copula, pl.)",
    "पर": "on / upon / but",
}


def shade_cell(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run()
    r.font.name = "Times New Roman"
    r.font.size = Pt(10)
    fld1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instr = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fld2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fld3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    r._r.append(fld1)
    r._r.append(instr)
    r._r.append(fld2)
    r._r.append(fld3)


def add_bottom_border(paragraph, color_hex="1E3A8A", sz="12"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color_hex}"/></w:pBdr>')
    pPr.append(pBdr)


def add_styled_table(doc, headers, rows, right_align_cols=None, red_cells=None, font_pt=9.5):
    right_align_cols = right_align_cols or set()
    red_cells = red_cells or set()
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for j, h in enumerate(headers):
        c = hdr_row.cells[j]
        shade_cell(c, "F1F5F9")
        set_cell_margins(c, top=80, bottom=80, left=100, right=100)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if j in right_align_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font_pt)
        r.font.color.rgb = DARK

    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(row_vals):
            c = row.cells[j]
            set_cell_margins(c, top=65, bottom=65, left=100, right=100)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if j in right_align_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = p.add_run(str(val))
            r.font.size = Pt(font_pt)
            if (i, j) in red_cells:
                r.bold = True
                r.font.color.rgb = CRIMSON
            else:
                r.font.color.rgb = DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    return tbl


def main():
    manifest = json.loads((RESULTS_DIR / "ingestion_manifest.json").read_text(encoding="utf-8"))
    val = json.loads((RESULTS_DIR / "validation_stats.json").read_text(encoding="utf-8"))
    noise = json.loads((RESULTS_DIR / "noise_audit.json").read_text(encoding="utf-8"))
    lex = json.loads((RESULTS_DIR / "lexical_stats.json").read_text(encoding="utf-8"))
    lengths = json.loads((RESULTS_DIR / "length_stats.json").read_text(encoding="utf-8"))

    raw = lex["raw"]
    clean = lex["clean"]
    cmp_d = lex["comparison"]
    aud = noise["combined_audit"]["categories"]
    comb_val = val["combined"]
    sl = lengths["sentence_length_words"]
    cp = lengths["word_length_codepoints"]
    ak = lengths["word_length_aksharas"]
    ratio = lengths["codepoint_to_akshara_ratio"]

    hai_raw_freq = next((x["freq"] for x in raw["top_25"] if x["token"] == "है"), 99080)
    hai_clean_freq = next((x["freq"] for x in clean["top_25"] if x["token"] == "है"), 325117)
    hai_jump = round((hai_clean_freq - hai_raw_freq) / hai_raw_freq * 100, 1)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.27)
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(0.72)
    sec.bottom_margin = Inches(0.72)
    sec.left_margin = Inches(0.75)
    sec.right_margin = Inches(0.75)
    sec.different_first_page_header_footer = True
    add_page_number_footer(sec)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = DARK

    def p_center(text, pt=11, bold=False, italic=False, color=DARK, space_after=4, space_before=0):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        r.font.size = Pt(pt)
        r.bold = bold
        r.italic = italic
        r.font.color.rgb = color
        return p

    def p_body(text, space_after=6, bold_prefix=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.25
        if bold_prefix:
            rb = p.add_run(bold_prefix)
            rb.bold = True
            rb.font.size = Pt(11)
        r = p.add_run(text)
        r.font.size = Pt(11)
        return p

    def h1_chapter(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(15)
        r.font.color.rgb = DARK
        add_bottom_border(p, "1E3A8A", "12")
        return p

    def h2_sec(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = NAVY
        return p

    def add_fig(img_path: Path, caption: str, width_in: float = 6.3):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
        p_cap = p_center(caption, pt=9.5, bold=True, color=MUTED, space_after=8)
        return p_cap

    # ==================== PAGE 1: COVER ====================
    hdr_tbl = doc.add_table(rows=1, cols=2)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = hdr_tbl.rows[0].cells
    c0.width = Inches(4.5)
    c1.width = Inches(2.2)
    p0 = c0.paragraphs[0]
    if (ASSETS_DIR / "rvce_crest.png").exists():
        p0.add_run().add_picture(str(ASSETS_DIR / "rvce_crest.png"), width=Inches(0.68))
        p0.add_run("  ")
    r_col = p0.add_run("RV College of Engineering®\n")
    r_col.bold = True
    r_col.font.size = Pt(12.5)
    r_adr = p0.add_run("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India")
    r_adr.font.size = Pt(8.5)
    r_adr.font.color.rgb = MUTED

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_web = p1.add_run("www.rvce.edu.in\nTel: +91-80-68188100\n+91-80-68188111")
    r_web.font.size = Pt(8.5)
    r_web.font.color.rgb = MUTED

    p_center("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 13, bold=True, space_before=18, space_after=12)
    p_center("STATISTICAL ANALYSIS AND PREPROCESSING OF A\nMULTI-CORPUS HINDI DATASET", 15.5, bold=True, color=CRIMSON, space_after=14)
    p_center("Natural Language Processing\nExperiential Learning\nREPORT", 12.5, bold=True, space_after=14)
    p_center("Submitted by", 11, italic=True, space_after=8)

    team_tbl = doc.add_table(rows=4, cols=2)
    team_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx in range(4):
        row = team_tbl.rows[idx]
        row.cells[0].width = Inches(3.2)
        row.cells[1].width = Inches(2.0)
        p_l = row.cells[0].paragraphs[0]
        r_l = p_l.add_run(f"[Team Member {idx+1}]")
        r_l.bold = True
        r_l.font.size = Pt(11.5)
        r_l.font.color.rgb = CRIMSON
        p_r = row.cells[1].paragraphs[0]
        p_r.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_r = p_r.add_run(f"[USN {idx+1}]")
        r_r.bold = True
        r_r.font.size = Pt(11.5)
        r_r.font.color.rgb = CRIMSON

    p_center("Under the guidance of", 11, italic=True, space_before=16, space_after=4)
    p_center("[Guide Name]", 11.5, bold=True, space_after=2)
    p_center("Assistant Professor\nDepartment of Computer Science and Engineering\nRV College of Engineering", 11, space_after=18)
    p_center("In partial fulfilment for the award of degree of", 11, italic=True, space_after=4)
    p_center("Bachelor of Engineering", 12, bold=True, space_after=2)
    p_center("in", 11, space_after=2)
    p_center("Department of Computer Science and Engineering", 12, bold=True, space_after=8)
    p_center("2025-2026", 12, bold=True)
    doc.add_page_break()

    # ==================== PAGE 2: CERTIFICATE ====================
    if (ASSETS_DIR / "rvce_crest.png").exists():
        p_crest = p_center("", space_after=4)
        p_crest.add_run().add_picture(str(ASSETS_DIR / "rvce_crest.png"), width=Inches(0.8))
    p_center("RV College of Engineering®", 14, bold=True, space_after=2)
    p_center("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India", 9, color=MUTED, space_after=14)
    p_center("CERTIFICATE", 14, bold=True, space_after=14)
    p_body(
        "Certified that the project work titled Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset "
        "is carried out by [Team Member 1] ([USN 1]), [Team Member 2] ([USN 2]), [Team Member 3] ([USN 3]), and "
        "[Team Member 4] ([USN 4]) who are bonafide students of RV College of Engineering, Bengaluru, in partial fulfilment "
        "for the award of degree of Bachelor of Engineering in Computer Science and Engineering (CSE) of the "
        "Visvesvaraya Technological University, Belagavi during the academic year 2025-2026. It is certified that all "
        "corrections/suggestions indicated for the Internal Assessment have been incorporated in the report deposited in the "
        "departmental library. The report has been approved as it satisfies the academic requirements in respect of "
        "experiential learning work prescribed by the institution for the said degree.",
        space_after=36,
    )
    sig_tbl = doc.add_table(rows=1, cols=2)
    sig_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_tbl.rows[0].cells[0].width = Inches(3.4)
    sig_tbl.rows[0].cells[1].width = Inches(3.3)
    sig_tbl.rows[0].cells[0].paragraphs[0].add_run("Signature of Guide\n\nGuide Name:").bold = True
    pr_sig = sig_tbl.rows[0].cells[1].paragraphs[0]
    pr_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pr_sig.add_run("Signature of Head of the Department /\nProgram Coordinator").bold = True

    p_center("External Viva", 11.5, bold=True, space_before=48, space_after=16)
    viva_tbl = doc.add_table(rows=1, cols=2)
    viva_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    viva_tbl.rows[0].cells[0].width = Inches(3.4)
    viva_tbl.rows[0].cells[1].width = Inches(3.3)
    viva_tbl.rows[0].cells[0].paragraphs[0].add_run("Name of Examiners\n\n1.\n\n2.").bold = True
    pr_viva = viva_tbl.rows[0].cells[1].paragraphs[0]
    pr_viva.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pr_viva.add_run("Signature with Date").bold = True
    doc.add_page_break()

    # ==================== PAGE 3: DECLARATION ====================
    if (ASSETS_DIR / "rvce_crest.png").exists():
        p_crest2 = p_center("", space_after=4)
        p_crest2.add_run().add_picture(str(ASSETS_DIR / "rvce_crest.png"), width=Inches(0.8))
    p_center("RV College of Engineering®", 14, bold=True, space_after=2)
    p_center("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India", 9, color=MUTED, space_after=14)
    p_center("DECLARATION", 14, bold=True, space_after=14)
    p_body(
        "We, [Team Member 1], [Team Member 2], [Team Member 3], and [Team Member 4], students of Fifth semester B.E., "
        "Department of Computer Science and Engineering, RV College of Engineering, Bengaluru, hereby declare that "
        "Experiential Learning (Lab) titled 'Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset' "
        "has been carried out by us and submitted in partial fulfilment for the award of degree of Bachelor of Engineering "
        "in Computer Science and Engineering (CSE) during the academic year 2025-26."
    )
    p_body(
        "We also declare that any Intellectual Property Rights generated out of this project carried out at RVCE will be "
        "the property of RV College of Engineering®, Bengaluru and we will be one of the authors of the same.",
        space_after=20,
    )
    p_body("Place: Bengaluru\nDate:", space_after=18)
    dec_tbl = doc.add_table(rows=5, cols=2)
    dec_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    dec_tbl.rows[0].cells[0].paragraphs[0].add_run("Name").bold = True
    pr_dh = dec_tbl.rows[0].cells[1].paragraphs[0]
    pr_dh.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pr_dh.add_run("Signature").bold = True
    for idx in range(1, 5):
        dec_tbl.rows[idx].cells[0].width = Inches(4.5)
        dec_tbl.rows[idx].cells[1].width = Inches(2.2)
        dec_tbl.rows[idx].cells[0].paragraphs[0].add_run(f"{idx}. [TEAM MEMBER {idx}] ([USN {idx}])").bold = True
    doc.add_page_break()

    # ==================== PAGE 4: ABSTRACT ====================
    h1_chapter("ABSTRACT")
    p_body(
        "Hindi (हिन्दी) is an Indo-Aryan language spoken by over 600 million people globally and written in the "
        "Devanagari abugida script. Despite Hindi being the most widely spoken Indian language, single-source web-crawled "
        "corpora suffer from severe domain skew and real-world noise—including Wikipedia markup, embedded English tokens, "
        "Arabic and Devanagari numerals, URLs, and boundary punctuation (both danda । and period .) attached directly to words. "
        "Such artifacts inflate vocabulary size, distort Type-Token Ratios (TTR), and degrade downstream NLP models."
    )
    p_body(
        f"This project designs and executes a reproducible multi-corpus acquisition, noise-auditing, cleaning, sentence "
        f"segmentation, and statistical profiling pipeline over {manifest['total_docs']:,} Hindi documents ({comb_val['utf8_mb']} MB; "
        f"{comb_val['lines']:,} lines) drawn from four complementary domains: Plaintext Hindi Wikipedia (10,000 encyclopedic articles), "
        f"AI4Bharat Sangraha (10,000 curated verified/hin web documents), AI4Bharat IndicCorp v2 (25,000 news/web paragraphs), "
        f"and CFILT IITB English–Hindi (5,000 grouped formal/parallel documents totaling 50,000 sentences). Following strict UTF-8 and "
        f"LF validation, a raw noise audit across {raw['total_types']:,} unique types reveals {aud['attached_punctuation']['affected_types']:,} "
        f"types ({aud['attached_punctuation']['pct_of_raw_v']:.2f}%) with attached punctuation, {aud['english_latin']['affected_types']:,} "
        f"types ({aud['english_latin']['pct_of_raw_v']:.2f}%) containing English/Latin letters, {aud['digits_numerals']['affected_types']:,} "
        f"types ({aud['digits_numerals']['pct_of_raw_v']:.2f}%) containing numerals, and {aud['zwj_zwnj']['affected_types']:,} valid "
        f"Devanagari types containing ZWJ/ZWNJ joiners."
    )
    p_body(
        f"A dual-output regular-expression cleaning pipeline strips URLs, non-Devanagari characters, and numerals while "
        f"preserving the Devanagari Unicode block (U+0900–U+097F) and ZWJ/ZWNJ joiners. Cleaning removes only "
        f"{abs(cmp_d['tokens_change_pct']):.2f}% of total tokens (from {raw['total_tokens']:,} to {clean['total_tokens']:,}) yet eliminates "
        f"{abs(cmp_d['types_change_pct']):.2f}% of unique word types (from {raw['total_types']:,} down to {clean['total_types']:,}), "
        f"lowering TTR from {raw['ttr']:.4f} to {clean['ttr']:.4f} and cutting the vocabulary required for 90% corpus coverage by "
        f"{abs(cmp_d['cov90_change_pct']):.2f}% (from {raw['coverage']['90']['types_needed']:,} to {clean['coverage']['90']['types_needed']:,} types)."
    )
    p_body(
        f"Using the Indic NLP Library (lang='hi') with custom abbreviation protection (preserving tokens such as डॉ., श्री., and रु.), "
        f"the corpus is segmented into {lengths['total_sentences']:,} sentences with a mean length of {sl['mean']:.2f} words "
        f"(median {sl['median']:.1f}, mode {sl['mode']}, 95th percentile {sl['p95']:.0f}). Rank-frequency analysis confirms Zipfian behavior "
        f"(alpha ≈ {clean['zipf_alpha']:.2f}) with {clean['hapax_pct']:.2f}% hapax legomena ({clean['hapax_count']:,} types). Comparing Python "
        f"code-point length (len()) against Unicode grapheme clusters (regex \\X) shows unique Hindi types average {cp['mean']:.2f} code points "
        f"but only {ak['mean']:.2f} visual aksharas ({ratio:.2f}x shorter), motivating script-aware tokenization and subword modeling."
    )
    doc.add_page_break()

    # ==================== PAGE 5: TABLE OF CONTENTS ====================
    p_center("TABLE OF CONTENTS", 15, bold=True, space_after=18)
    add_styled_table(
        doc,
        ["Chapter", "Title", "Section Scope"],
        [
            ["Chapter 1", "Introduction", "Motivation, Hindi typology, multi-corpus rationale, Objectives"],
            ["Chapter 2", "Solution Design", "Architecture, multi-corpus validation, dual cleaning, segmentation, aksharas, complexity"],
            ["Chapter 3", "Implementation Details", "Tech stack, ingestion, noise audit regexes, segmentation & plotting"],
            ["Chapter 4", "Results and Discussion", "Noise audit, cross-domain comparison, Zipf, coverage, lengths, edge cases"],
            ["Chapter 5", "Conclusion and Future Scope", "Engineering insights and Phase-2 roadmap"],
            ["Chapter 6", "References", "10 IEEE academic citations"],
        ],
        font_pt=10.5,
    )
    doc.add_page_break()

    # ==================== CHAPTER 1 ====================
    h1_chapter("Chapter 1: Introduction")
    p_body(
        "Natural Language Processing (NLP) systems—from statistical n-gram language models and information retrieval engines "
        "to modern transformer architectures—depend directly on the cleanliness and distributional properties of their training corpora. "
        "Before training a subword tokenizer, selecting a vocabulary budget, or configuring context window lengths, an NLP engineer must "
        "measure the empirical statistics of the target language: how fast vocabulary grows, how skewed word frequencies are, what forms "
        "of noise corrupt raw text, and how words map onto script units."
    )
    p_body(
        "Hindi (हिन्दी) is an Indo-Aryan language with over 600 million speakers, written in the Devanagari abugida script. "
        "Unlike isolating English or heavily agglutinative Dravidian languages, Hindi combines inflectional morphology with analytical "
        "postpositions (के, में, की, से, का, को) and complex auxiliary verb chains (किया जा रहा है). At the script level, Devanagari attaches "
        "dependent vowel signs (matras such as ि, ी, ु, ो), nasalization marks (anusvara ं, candrabindu ँ), and virama/halant (्) "
        "consonant conjuncts, meaning a single user-perceived visual syllable (akshara) routinely spans three to five Unicode code points."
    )
    p_body(
        "Moreover, relying on a single corpus introduces severe domain bias: Wikipedia over-represents encyclopedic templates and "
        "citations, while web crawls over-represent conversational slang and boilerplate. Combining multiple complementary Hindi corpora—"
        "encyclopedic, curated web, news crawl, and parallel formal text—creates a far stronger foundation for general-purpose Hindi NLP, "
        "provided raw noise (markup, mixed English, numerals, and glued punctuation such as है। vs. है) is systematically audited and removed."
    )
    h2_sec("Objectives")
    for obj in [
        f"Acquire and merge a multi-corpus Hindi dataset ({manifest['total_docs']:,} documents, {comb_val['utf8_mb']} MB) spanning Hindi Wikipedia, AI4Bharat Sangraha (verified/hin), AI4Bharat IndicCorp v2 (hi-1), and CFILT IITB English–Hindi (hi), with strict UTF-8 and LF validation.",
        "Perform a quantitative noise audit across four categories—attached punctuation, English/Latin tokens, ASCII/Devanagari numerals, and ZWJ/ZWNJ joiners—both globally and per source domain.",
        "Design a dual-output regex cleaning pipeline yielding a clean word-level corpus (hindi_clean_words.txt) and a punctuation-preserving corpus (hindi_clean_for_sentences.txt).",
        "Compare core lexical statistics before and after cleaning: total tokens (N), unique types (V), Type-Token Ratio (TTR), hapax legomena (f = 1), top frequent words, and vocabulary coverage thresholds (10% to 99%).",
        "Segment cleaned paragraphs into sentences using Indic NLP (lang='hi') augmented with Hindi abbreviation protection, and profile sentence-length distributions.",
        "Quantify the divergence between naive Unicode code-point length (len()) and visual Devanagari akshara length (regex \\X), and visualize Zipf's Law, coverage curves, length histograms, and cross-corpus metrics.",
    ]:
        p = doc.add_paragraph(obj, style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(3)
    doc.add_page_break()

    # ==================== CHAPTER 2 ====================
    h1_chapter("Chapter 2: Solution Design")
    h2_sec("2.1. System Architecture")
    p_body(
        "The project is structured as a modular, memory-bounded streaming pipeline capable of profiling multi-domain Hindi corpora "
        "efficiently on both local Python environments and Google Colab. Raw documents from four distinct sources are ingested to disk, "
        "validated for UTF-8 and LF integrity, audited in their raw state, and routed through a dual-branch cleaning stage feeding two "
        "analytical tracks: word-level lexical/script profiling and sentence-level segmentation."
    )
    if (PLOTS_DIR / "fig0_architecture.png").exists():
        add_fig(PLOTS_DIR / "fig0_architecture.png", "Fig. 1. End-to-End Multi-Corpus Hindi Acquisition, Cleaning, and Statistical Profiling Pipeline", 6.4)

    h2_sec("2.2. Multi-Corpus Acquisition and Encoding Validation")
    p_body(
        "Four complementary corpora are unified into hindi_raw.txt while retaining per-source copies under corpus_sources/: "
        "(1) Plaintext Hindi Wikipedia (10,000 articles from local gzip dump, encyclopedic register), (2) AI4Bharat Sangraha "
        "(10,000 curated verified/hin web documents), (3) AI4Bharat IndicCorp v2 (25,000 hi-1 news and web crawl paragraphs), and "
        "(4) CFILT IITB En–Hi (5,000 grouped documents of 10 Hindi parallel sentences each). Strict UTF-8 decoding, BOM inspection, "
        "CRLF-to-LF normalization, and baseline line/word/byte counts are recorded before any NLP analysis."
    )
    h2_sec("2.3. Noise Audit and Dual-Output Cleaning Strategy")
    p_body(
        "Word-frequency profiling and sentence segmentation impose conflicting punctuation constraints: stripping danda (।) and periods (.) "
        "is essential to merge है।, है,, and है. into है during vocabulary counting, yet stripping those boundary markers destroys sentence breaks. "
        "Accordingly, the cleaning stage generates two synchronized files in a single streaming pass:"
    )
    for b_pre, b_txt in [
        ("URL and E-mail Removal: ", "Compiled regex strips http://, https://, www., and email tokens before character filtering."),
        ("Sentence-Preserving Output (hindi_clean_for_sentences.txt): ", "Retains Devanagari Unicode block (U+0900–U+097F, including danda । and double danda ॥), ZWJ/ZWNJ (U+200C–U+200D), whitespace, and Western boundary markers (. ? ! |)."),
        ("Word-Only Output (hindi_clean_words.txt): ", "Excludes Devanagari danda/double danda (U+0964–U+0965), Devanagari numerals (U+0966–U+096F), abbreviation sign (U+0970), and all ASCII punctuation/Latin/digits, keeping strictly Devanagari letters/matras (U+0901–U+0963, U+0971–U+097F) and ZWJ/ZWNJ joiners."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        rb = p.add_run(b_pre)
        rb.bold = True
        p.add_run(b_txt)

    h2_sec("2.4. Abbreviation-Protected Sentence Segmentation")
    p_body(
        "Standard punctuation splitters misinterpret periods inside common Hindi and English abbreviations—such as डॉ. (Dr.), श्री. (Sri), "
        "श्रीमती. (Smt.), प्रो. (Prof.), नं. (No.), कि. (km/approx.), वि., ई. (CE), ई.पू. (BCE), पृ. (page), सं. (number), रु. (Rupees), "
        "स्व., पं., and मा.—as sentence boundaries. Prior to invoking indicnlp.tokenize.sentence_tokenize.sentence_split(..., lang='hi'), "
        "abbreviations are sorted longest-first (so ई.पू. matches before ई.), masked with unique placeholders (__ABBR0__–__ABBR22__), and "
        "restored post-split. Fragments shorter than two Devanagari words are filtered out."
    )
    h2_sec("2.5. Statistical Laws and Script-Aware Length Modeling")
    p_body(
        "For both raw and cleaned corpora, the analyzer measures total tokens N, unique types V, Type-Token Ratio (TTR = V/N), "
        "hapax legomena (f = 1), and cumulative coverage thresholds from 10% to 99%. Zipf's Law models rank-frequency decay as "
        "f(r) ∝ 1 / r^alpha, fitted via ordinary least squares on log10(rank) vs. log10(frequency). Python's len(word) (UTF-32 code points) "
        "is contrasted against Unicode Standard Annex #29 extended grapheme clusters via regex.findall(r'\\X', word)."
    )
    if (PLOTS_DIR / "fig0_akshara_diagram.png").exists():
        add_fig(PLOTS_DIR / "fig0_akshara_diagram.png", 'Fig. 2. Unicode Code Points vs. Extended Grapheme Clusters (\\X) for Hindi Word "हिन्दी"', 6.2)

    h2_sec("2.6. Data Structures and Computational Complexity")
    add_styled_table(
        doc,
        ["Stage / Component", "Data Structure / Algorithm", "Time Complexity", "Purpose in Pipeline"],
        [
            ["Multi-Corpus Ingestion", "Buffered streaming I/O & PyArrow batches", "O(N)", f"Merge {manifest['total_docs']:,} docs in O(1) memory"],
            ["Frequency Counting", "collections.Counter (hash map)", "O(N) avg.", f"Count {raw['total_tokens']/1e6:.2f}M raw / {clean['total_tokens']/1e6:.2f}M clean tokens"],
            ["Zipf & Coverage Ranking", "Timsort (most_common())", "O(V log V)", f"Sort {clean['total_types']:,} types & fit log-log alpha"],
            ["Dual Text Cleaning", "Pre-compiled DFA/NFA Regex", "O(C) chars", "Single-pass URL, script & space cleanup"],
            ["Sentence Segmentation", "Longest-first placeholder map + Indic NLP", "O(C) chars", f"Split {comb_val['lines']:,} lines into {lengths['total_sentences']:,} sentences"],
            ["Akshara Measurement", "regex.findall(r'\\X', w) + NumPy", "O(sum |w|) over V", "Compare code points vs. grapheme clusters"],
        ],
    )
    doc.add_page_break()

    # ==================== CHAPTER 3 ====================
    h1_chapter("Chapter 3: Implementation Details")
    h2_sec("3.1. Environment and Technology Stack")
    p_body(
        "The modular pipeline (step1_ingest_corpora.py through step6_generate_plots.py) and its companion Google Colab notebook "
        "(Hindi_NLP_Phase1.ipynb) were implemented in Python 3.12. Table 1 summarizes the software stack."
    )
    add_styled_table(
        doc,
        ["Category", "Library / Tool", "Role in Implementation"],
        [
            ["Dataset Ingestion", "huggingface_hub, pyarrow, requests", "Stream & parse Wikipedia gzip, Sangraha, IndicCorp v2, IITB En–Hi"],
            ["Encoding Validation", "Python strict UTF-8 / file, wc, dos2unix, iconv", "UTF-8 verification, BOM/CRLF->LF normalization, baseline counts"],
            ["Hindi NLP", "indic-nlp-library (0.92)", "Devanagari-aware sentence segmentation (lang='hi')"],
            ["Unicode Graphemes", "regex (\\X)", "UAX #29 extended grapheme cluster counting for Hindi aksharas"],
            ["Statistics & Arrays", "collections.Counter, numpy, scipy.stats", "Token/type counts, Zipf OLS fit, mean, median, mode, percentiles"],
            ["Visualization & Export", "matplotlib, seaborn, python-pptx, python-docx", "High-DPI diagnostic plots, editable PPTX/DOCX, Edge PDF rendering"],
        ],
    )
    h2_sec("3.2. Multi-Corpus Ingestion & Encoding Verification")
    p_body(
        f"step1_ingest_corpora.py streams 10,000 Wikipedia articles from hindi-wiki/data/hiwiki_01_of_01.txt.gz, "
        f"25,000 news/web paragraphs from ai4bharat/IndicCorpV2 (data/hi-1.txt), 5,000 grouped formal/parallel documents (50,000 sentences) "
        f"from cfilt/iitb-english-hindi, and 10,000 curated documents from ai4bharat/sangraha (verified/hin). step2_validate_encoding.py verifies "
        f"strict UTF-8 decoding with zero malformed sequences, confirming {comb_val['lines']:,} lines, {comb_val['whitespace_words']:,} "
        f"whitespace words, and {comb_val['utf8_bytes']:,} bytes ({comb_val['utf8_mb']} MB)."
    )
    h2_sec("3.3. Corpus Profiling & Noise Audit Implementation")
    p_body(
        "step3_noise_audit_and_clean.py scans the raw vocabulary using four compiled audit patterns—attached punctuation, Latin letters "
        "([A-Za-z]), numerals ([0-9\\u0966-\\u096F]), and ZWJ/ZWNJ joiners ([\\u200C\\u200D])—and applies the dual-output cleaning patterns "
        "in one streaming pass:"
    )
    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.25)
    p_code.paragraph_format.space_after = Pt(6)
    r_code = p_code.add_run(
        'URL_RE         = re.compile(r"https?://\\S+|www\\.\\S+|\\S+@\\S+")\n'
        'KEEP_SENT_RE   = re.compile(r"[^\\u0900-\\u097F\\u200C\\u200D\\s.?!|]")\n'
        'KEEP_WORDS_RE  = re.compile(r"[^\\u0901-\\u0963\\u0971-\\u097F\\u200C\\u200D\\s]")\n'
        'MULTI_SPACE_RE = re.compile(r"\\s+")'
    )
    r_code.font.name = "Consolas"
    r_code.font.size = Pt(9)

    h2_sec("3.4. Segmentation, Akshara Extraction & Visualization")
    p_body(
        f"step4_lexical_and_zipf_analysis.py profiles raw vs. clean tokens globally and per source. step5_segment_and_lengths.py masks 23 "
        f"Hindi/English abbreviations, runs sentence_split(..., lang='hi'), filters fragments < 2 words to emit {lengths['total_sentences']:,} "
        f"sentences, and evaluates len(w) vs. len(regex.findall(r'\\X', w)) over all {clean['total_types']:,} unique types. "
        f"step6_generate_plots.py renders the 2x2 diagnostic figure, individual panels, and the cross-corpus domain comparison chart."
    )
    doc.add_page_break()

    # ==================== CHAPTER 4 ====================
    h1_chapter("Chapter 4: Results and Discussion")
    h2_sec("4.1. Raw Corpus Noise Audit")
    p_body(
        f"Profiling the {manifest['total_docs']:,} raw multi-corpus documents ({raw['total_tokens']:,} tokens; {raw['total_types']:,} unique types) "
        f"uncovered substantial vocabulary fragmentation. Table 2 details the four audited noise categories."
    )
    add_styled_table(
        doc,
        ["Noise Category", "Affected Types", "% of Raw V", "Representative Examples & Action Taken"],
        [
            ["Attached Punctuation", f"{aud['attached_punctuation']['affected_types']:,}", f"{aud['attached_punctuation']['pct_of_raw_v']:.2f}%", "है।, हैं।, है,, था।, है. — Stripped in word file"],
            ["English / Latin Letters", f"{aud['english_latin']['affected_types']:,}", f"{aud['english_latin']['pct_of_raw_v']:.2f}%", "of, the, and, s, in, ISBN — Removed"],
            ["Digits / Numerals", f"{aud['digits_numerals']['affected_types']:,}", f"{aud['digits_numerals']['pct_of_raw_v']:.2f}%", "1, 2, 10, 3, 5 & Devanagari ०–९ — Removed"],
            ["ZWJ / ZWNJ Joiners", f"{aud['zwj_zwnj']['affected_types']:,}", f"{aud['zwj_zwnj']['pct_of_raw_v']:.2f}%", "सन्‌, राज्‍य, उन्‍होंने, दिल्‍ली — Preserved"],
        ],
        right_align_cols={1, 2},
        red_cells={(0, 1)},
    )

    h2_sec("4.2. Multi-Corpus Cross-Domain Comparison")
    p_body("Evaluating the four constituent corpora individually highlights why multi-corpus blending matters for robust Hindi NLP (Table 3 & Fig. 3).")
    src_meta = [
        ("wikipedia", "Hindi Wikipedia (Local)", "Encyclopedic"),
        ("sangraha", "AI4Bharat Sangraha (verified/hin)", "Curated Web"),
        ("indiccorp", "AI4Bharat IndicCorp v2 (hi-1)", "News & Web Crawl"),
        ("iitb", "CFILT IITB En-Hi (hi side)", "Formal / Parallel"),
    ]
    src_rows = []
    for k, sname, dom in src_meta:
        sr, sc = lex["sources"][k]["raw"], lex["sources"][k]["clean"]
        sa = noise["source_audits"][k]["categories"]
        docs = manifest["sources"]["iitb_en_hi" if k == "iitb" else k]["docs"]
        src_rows.append([
            sname, dom, f"{docs:,}", f"{sr['total_tokens']:,}", f"{sc['total_tokens']:,}",
            f"{sc['total_types']:,}", f"{sc['ttr']:.4f}", f"{sa['attached_punctuation']['pct_of_raw_v']:.1f}%"
        ])
    add_styled_table(
        doc,
        ["Corpus Source", "Domain", "Docs", "Raw Tokens", "Clean Tokens", "Clean Types", "Clean TTR", "Punct Noise"],
        src_rows,
        right_align_cols={2, 3, 4, 5, 6, 7},
        font_pt=8.8,
    )
    if (PLOTS_DIR / "fig5_corpus_comparison.png").exists():
        add_fig(PLOTS_DIR / "fig5_corpus_comparison.png", "Fig. 3. Cross-Domain Comparison of Clean Token Volume, TTR Reduction, and Raw Noise Across Four Hindi Corpora", 6.4)

    h2_sec("4.3. Before vs. After Cleaning Comparison")
    p_body(
        f"Table 4 compares the unified multi-corpus metrics before and after cleaning. Removing just {abs(cmp_d['tokens_change_pct']):.2f}% "
        f"of running tokens eliminated {abs(cmp_d['types_change_pct']):.2f}% of unique types ({cmp_d['types_removed']:,} noisy types purged)."
    )
    add_styled_table(
        doc,
        ["Corpus Metric", "Raw Corpus", "Clean Corpus", "Change (%)"],
        [
            ["Total Tokens (N)", f"{raw['total_tokens']:,}", f"{clean['total_tokens']:,}", f"{cmp_d['tokens_change_pct']:+.2f}%"],
            ["Total Unique Types (V)", f"{raw['total_types']:,}", f"{clean['total_types']:,}", f"{cmp_d['types_change_pct']:+.2f}%"],
            ["Type-Token Ratio (TTR)", f"{raw['ttr']:.6f}", f"{clean['ttr']:.6f}", f"{cmp_d['ttr_change_pct']:+.2f}%"],
            ["Hapax Legomena (f = 1)", f"{raw['hapax_count']:,} ({raw['hapax_pct']:.2f}%)", f"{clean['hapax_count']:,} ({clean['hapax_pct']:.2f}%)", f"{cmp_d['hapax_change_pct']:+.2f}%"],
            ["Types for 50% Coverage", f"{raw['coverage']['50']['types_needed']:,}", f"{clean['coverage']['50']['types_needed']:,}", f"{cmp_d['cov50_change_pct']:+.2f}%"],
            ["Types for 90% Coverage", f"{raw['coverage']['90']['types_needed']:,}", f"{clean['coverage']['90']['types_needed']:,}", f"{cmp_d['cov90_change_pct']:+.2f}%"],
            ["Types for 95% Coverage", f"{raw['coverage']['95']['types_needed']:,}", f"{clean['coverage']['95']['types_needed']:,}", f"{cmp_d['cov95_change_pct']:+.2f}%"],
        ],
        right_align_cols={1, 2, 3},
        red_cells={(1, 2), (1, 3), (2, 2), (3, 2), (5, 2), (5, 3), (6, 2), (6, 3)},
    )

    h2_sec("4.4. Top Frequent Words: Effect of Cleaning")
    p_body(
        f"In the raw corpus, है। (rank 8; 158,820 occurrences) split the copula है away from its bare form (rank 11; {hai_raw_freq:,}), "
        f"while Wikipedia markup == (60,600), * (55,787), and === (48,832) polluted the top-25 list. Cleaning merged है।, है,, and है. "
        f"back into है, elevating its count to {hai_clean_freq:,} (+{hai_jump}%) at rank 3. All top-10 clean tokens are closed-class Hindi "
        f"postpositions, auxiliaries, and conjunctions (Table 5)."
    )
    top_rows = [
        [str(i + 1), raw["top_25"][i]["token"], f"{raw['top_25'][i]['freq']:,}", clean["top_25"][i]["token"], GLOSSES.get(clean["top_25"][i]["token"], ""), f"{clean['top_25'][i]['freq']:,}"]
        for i in range(10)
    ]
    add_styled_table(
        doc,
        ["Rank", "Raw Type", "Raw Freq", "Clean Type", "English Gloss", "Clean Freq"],
        top_rows,
        right_align_cols={0, 2, 5},
        red_cells={(7, 2), (2, 5)},
    )

    h2_sec("4.5. Zipf's Law and Vocabulary Coverage Analysis")
    p_body(
        f"Figure 4 plots word rank against frequency (alpha ≈ {clean['zipf_alpha']:.2f}) and cumulative vocabulary coverage (Table 6). "
        f"Just {clean['coverage']['50']['types_needed']:,} types ({clean['coverage']['50']['pct_of_types']:.2f}% of V) cover 50% of running tokens, "
        f"whereas 95% coverage requires {clean['coverage']['95']['types_needed']:,} types and 99% requires {clean['coverage']['99']['types_needed']:,} types."
    )
    if (PLOTS_DIR / "hindi_nlp_phase1_plots.png").exists():
        add_fig(PLOTS_DIR / "hindi_nlp_phase1_plots.png", "Fig. 4. Diagnostic Plots: (1) Zipf's Law, (2) Coverage Curve, (3) Sentence Length, and (4) Word Length (Code Points vs. Aksharas)", 6.4)

    cov_rows = [
        [f"{pct}%", f"{raw['coverage'][pct]['types_needed']:,}", f"{raw['coverage'][pct]['pct_of_types']:.4f}%", f"{clean['coverage'][pct]['types_needed']:,}", f"{clean['coverage'][pct]['pct_of_types']:.4f}%"]
        for pct in ("10", "25", "50", "75", "90", "95", "99")
    ]
    add_styled_table(
        doc,
        ["Coverage Target", "Raw Types Needed", "% of Raw V", "Clean Types Needed", "% of Clean V"],
        cov_rows,
        right_align_cols={1, 2, 3, 4},
        red_cells={(4, 3), (4, 4), (5, 3), (5, 4)},
    )

    h2_sec("4.6. Sentence Segmentation and Length Distributions")
    p_body(
        f"Abbreviation-protected Indic NLP segmentation extracted {lengths['total_sentences']:,} clean Hindi sentences "
        f"(~{lengths['total_sentences']/manifest['total_docs']:.1f} sentences/doc). Representative output:"
    )
    for s in lengths["sample_sentences"][:4]:
        p_s = doc.add_paragraph(s, style="List Bullet")
        p_s.paragraph_format.space_after = Pt(2)

    add_styled_table(
        doc,
        ["Distribution Metric", "Mean", "Median", "Mode", "Std Dev", "Min / Max", "95th %ile"],
        [
            ["Sentence Length (Words)", f"{sl['mean']:.2f}", f"{sl['median']:.2f}", str(sl["mode"]), f"{sl['std']:.2f}", f"{sl['min']} / {sl['max']:,}", f"{sl['p95']:.2f}"],
            ["Word Length (Unicode Code Points)", f"{cp['mean']:.2f}", f"{cp['median']:.2f}", str(cp["mode"]), f"{cp['std']:.2f}", f"{cp['min']} / {cp['max']}", f"{cp['p95']:.2f}"],
            ["Word Length (Visual Aksharas \\X)", f"{ak['mean']:.2f}", f"{ak['median']:.2f}", str(ak["mode"]), f"{ak['std']:.2f}", f"{ak['min']} / {ak['max']}", f"{ak['p95']:.2f}"],
        ],
        right_align_cols={1, 2, 3, 4, 5, 6},
        red_cells={(2, 1), (2, 2), (2, 3), (2, 6)},
    )

    h2_sec("4.7. Edge Cases Handled")
    add_styled_table(
        doc,
        ["Edge Case", "Observed Issue in Raw Corpus", "NLP Pipeline Handling"],
        [
            ["Hindi & English Abbreviations", "Periods in डॉ., श्री., ई.पू., रु. trigger false breaks", "Longest-first masking to __ABBRn__ before sentence_split"],
            ["ZWJ / ZWNJ Joiners", f"Naive stripping breaks {aud['zwj_zwnj']['affected_types']:,} valid forms (सन्‌, राज्‍य)", "Explicitly whitelisted U+200C–U+200D in both regexes"],
            ["Devanagari Script Digits", "Numerals ०–९ lie inside U+0900–U+097F", "Excluded U+0964–U+0970 in word-level regex"],
            ["Wikipedia & UI Markup", "==, *, (_, s distort top-25 ranks", "Stripped completely via Devanagari-only word filter"],
            ["Extreme Sentence Outliers", f"Max sentence length {sl['max']:,} words compresses bins", f"Histogram clipped at 99th pct ({sl['p99']:.0f}) while keeping exact stats"],
            ["Single-Token Fragments", "Stray punctuation/tokens after sentence split", "Filtered out by enforcing >= 2 Devanagari words"],
        ],
    )
    doc.add_page_break()

    # ==================== CHAPTER 5 ====================
    h1_chapter("Chapter 5: Conclusion and Future Scope")
    p_body(
        f"This experiential learning project successfully designed and executed an end-to-end statistical profiling and preprocessing "
        f"pipeline across {manifest['total_docs']:,} Hindi documents ({raw['total_tokens']:,} raw tokens) unified from four distinct domains: "
        f"Plaintext Hindi Wikipedia, AI4Bharat Sangraha (verified/hin), AI4Bharat IndicCorp v2 (hi-1), and CFILT IITB English–Hindi. "
        f"Targeted cleaning sacrificed only {abs(cmp_d['tokens_change_pct']):.2f}% of tokens while purging {abs(cmp_d['types_change_pct']):.2f}% "
        f"of unique types and cutting 90%-coverage vocabulary by {abs(cmp_d['cov90_change_pct']):.2f}%. Zipfian decay (alpha ≈ {clean['zipf_alpha']:.2f}), "
        f"{clean['hapax_pct']:.2f}% hapax legomena, {sl['mean']:.2f}-word sentences, and {ratio:.2f}x code-point-to-akshara inflation provide "
        f"quantitative design baselines for Phase-2 Hindi modeling."
    )
    h2_sec("Future Scope")
    for fs in [
        "Subword Tokenizer Benchmarking: Train BPE, WordPiece, and Unigram SentencePiece tokenizers (8k–64k vocab) on hindi_clean_words.txt and compare fertility, compression ratio, and OOV rate across all four domains.",
        f"Hindi Morphological Analysis & Lemmatization: Measure how much of the {clean['hapax_pct']:.2f}% hapax tail collapses when Hindi inflectional verb and noun endings are lemmatized.",
        "Parametric Zipf–Mandelbrot & Heaps' Law Fitting: Fit vocabulary growth curves (V(N) = K N^beta) separately for Wikipedia, Sangraha, IndicCorp v2, and formal parallel text.",
        f"Downstream Language Modeling: Train Kneser-Ney n-gram and lightweight transformer language models on the {lengths['total_sentences']:,} clean Hindi sentences to quantify perplexity gains from cleaning.",
        "MinHash/LSH Deduplication: Incorporate near-duplicate document filtering across the merged corpora before Phase-2 pretraining.",
    ]:
        p = doc.add_paragraph(fs, style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(4)
    doc.add_page_break()

    # ==================== CHAPTER 6 ====================
    h1_chapter("Chapter 6: References")
    refs = [
        "[1] G. K. Zipf, Human Behavior and the Principle of Least Effort: An Introduction to Human Ecology. Cambridge, MA: Addison-Wesley, 1949.",
        "[2] M. S. U. H. Khan, P. Mehta, A. Sankar, U. Kumaravelan, S. Doddapaneni, G. B., V. Balan, S. Jain, A. Kunchukuttan, P. Kumar, R. Dabre, and M. M. Khapra, “IndicLLMSuite: A Blueprint for Creating Pre-training and Fine-Tuning Datasets for Indian Languages,” in Proc. 62nd Annual Meeting of the Association for Computational Linguistics (ACL), 2024.",
        "[3] D. Kakwani, A. Kunchukuttan, S. Golla, G. N. C., A. Bhattacharyya, M. M. Khapra, and P. Kumar, “IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual Language Models for Indian Languages,” in Findings of EMNLP, 2020.",
        "[4] A. Kunchukuttan, P. Mehta, and P. Bhattacharyya, “The IIT Bombay English–Hindi Parallel Corpus,” in Proc. 11th International Conference on Language Resources and Evaluation (LREC), 2018.",
        "[5] A. Kunchukuttan, “The IndicNLP Library,” [Online]. Available: https://github.com/anoopkunchukuttan/indic_nlp_library. [Accessed: 2026].",
        "[6] Unicode Consortium, “Unicode Standard Annex #29: Unicode Text Segmentation,” Unicode Technical Report, [Online]. Available: https://unicode.org/reports/tr29/. [Accessed: 2026].",
        "[7] D. Jurafsky and J. H. Martin, Speech and Language Processing, 3rd ed. (draft), Stanford University, 2024.",
        "[8] Q. Lhoest et al., “Datasets: A Community Library for Natural Language Processing,” in Proc. EMNLP (System Demonstrations), 2021, pp. 175–184.",
        "[9] G. Herdan, Type-Token Mathematics: A Textbook of Mathematical Linguistics. The Hague: Mouton, 1960.",
        "[10] T. Kudo and J. Richardson, “SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing,” in Proc. EMNLP (System Demonstrations), 2018, pp. 66–71.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(6)
        p.runs[0].font.size = Pt(10.5)

    out_docx = Path("Hindi_NLP_Report.docx")
    doc.save(out_docx)
    print(f"Saved full parity DOCX report: {out_docx}")


if __name__ == "__main__":
    main()
