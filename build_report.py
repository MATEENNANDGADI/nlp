"""Generate the full RVCE-style Multi-Corpus Hindi NLP Report in both PDF (via Edge headless) and DOCX."""

import json
import subprocess
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

RESULTS_DIR = Path("results")
PLOTS_DIR = Path("plots")
ASSETS_DIR = Path("assets")
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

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


def load_all_metrics():
    manifest = json.loads((RESULTS_DIR / "ingestion_manifest.json").read_text(encoding="utf-8"))
    val = json.loads((RESULTS_DIR / "validation_stats.json").read_text(encoding="utf-8"))
    noise = json.loads((RESULTS_DIR / "noise_audit.json").read_text(encoding="utf-8"))
    lex = json.loads((RESULTS_DIR / "lexical_stats.json").read_text(encoding="utf-8"))
    lengths = json.loads((RESULTS_DIR / "length_stats.json").read_text(encoding="utf-8"))
    return manifest, val, noise, lex, lengths


def build_html_report(manifest, val, noise, lex, lengths) -> str:
    raw = lex["raw"]
    clean = lex["clean"]
    cmp_d = lex["comparison"]
    aud = noise["combined_audit"]["categories"]
    comb_val = val["combined"]
    sl = lengths["sentence_length_words"]
    cp = lengths["word_length_codepoints"]
    ak = lengths["word_length_aksharas"]
    ratio = lengths["codepoint_to_akshara_ratio"]

    crest_uri = (ASSETS_DIR / "rvce_crest.png").resolve().as_uri()
    fig0_arch_uri = (PLOTS_DIR / "fig0_architecture.png").resolve().as_uri()
    fig0_ak_uri = (PLOTS_DIR / "fig0_akshara_diagram.png").resolve().as_uri()
    fig1_zipf_uri = (PLOTS_DIR / "fig1_zipf.png").resolve().as_uri()
    fig2_cov_uri = (PLOTS_DIR / "fig2_coverage.png").resolve().as_uri()
    fig3_sent_uri = (PLOTS_DIR / "fig3_sentence_length.png").resolve().as_uri()
    fig4_word_uri = (PLOTS_DIR / "fig4_word_length.png").resolve().as_uri()
    fig5_cmp_uri = (PLOTS_DIR / "fig5_corpus_comparison.png").resolve().as_uri()

    # Build source comparison rows
    src_meta = [
        ("wikipedia", "Hindi Wikipedia (Local)", "Encyclopedic"),
        ("sangraha", "AI4Bharat Sangraha (verified/hin)", "Curated Web"),
        ("indiccorp", "AI4Bharat IndicCorp v2 (hi-1)", "News & Web Crawl"),
        ("iitb", "CFILT IITB En-Hi (hi side)", "Formal / Parallel"),
    ]
    src_rows_html = ""
    for k, sname, dom in src_meta:
        sr = lex["sources"][k]["raw"]
        sc = lex["sources"][k]["clean"]
        sa = noise["source_audits"][k]["categories"]
        docs = manifest["sources"]["iitb_en_hi" if k == "iitb" else k]["docs"]
        src_rows_html += f"""
        <tr>
          <td>{sname}</td><td>{dom}</td><td class="num">{docs:,}</td>
          <td class="num">{sr['total_tokens']:,}</td><td class="num">{sc['total_tokens']:,}</td>
          <td class="num">{sc['total_types']:,}</td><td class="num">{sc['ttr']:.4f}</td>
          <td class="num">{sa['attached_punctuation']['pct_of_raw_v']:.1f}%</td>
        </tr>"""

    # Top 10 raw vs clean rows
    top10_rows = ""
    for i in range(10):
        rt = raw["top_25"][i]
        ct = clean["top_25"][i]
        gloss = GLOSSES.get(ct["token"], "function word")
        r_hi = ' class="hi-red"' if rt["token"] in ("है।", "==", "*") else ""
        c_hi = ' class="hi-red"' if ct["token"] == "है" else ""
        top10_rows += f"""
        <tr>
          <td class="num">{i+1}</td>
          <td class="deva">{rt['token']}</td><td class="num"{r_hi}>{rt['freq']:,}</td>
          <td class="deva">{ct['token']}</td><td>{gloss}</td><td class="num"{c_hi}>{ct['freq']:,}</td>
        </tr>"""

    # Coverage rows
    cov_rows = ""
    for pct in ("10", "25", "50", "75", "90", "95", "99"):
        rc = raw["coverage"][pct]
        cc = clean["coverage"][pct]
        hl = ' class="hi-red"' if pct in ("90", "95") else ""
        cov_rows += f"""
        <tr>
          <td>{pct}%</td>
          <td class="num">{rc['types_needed']:,}</td><td class="num">{rc['pct_of_types']:.4f}%</td>
          <td class="num"{hl}>{cc['types_needed']:,}</td><td class="num"{hl}>{cc['pct_of_types']:.4f}%</td>
        </tr>"""

    sample_sents_html = "".join(
        f"<li>{s}</li>" for s in lengths["sample_sentences"][:4]
    )

    hai_raw_freq = next((x["freq"] for x in raw["top_25"] if x["token"] == "है"), 99080)
    hai_clean_freq = next((x["freq"] for x in clean["top_25"] if x["token"] == "है"), 325117)
    hai_jump = round((hai_clean_freq - hai_raw_freq) / hai_raw_freq * 100, 1)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset</title>
<style>
@page {{
  size: A4;
  margin: 15mm 16mm 17mm 16mm;
  @bottom-right {{
    content: counter(page);
    font-family: 'Times New Roman', serif;
    font-size: 10pt;
  }}
}}
@page front {{
  @bottom-right {{ content: none; }}
}}
body {{
  font-family: 'Times New Roman', 'Nirmala UI', Georgia, serif;
  font-size: 10.5pt;
  line-height: 1.44;
  color: #111;
  margin: 0;
  padding: 0;
}}
.page-break {{ page-break-after: always; }}
.front-page {{ page: front; border: 1.5px solid #111; padding: 14mm 14mm; min-height: 238mm; box-sizing: border-box; position: relative; }}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 14px; }}
.hdr-left {{ display: flex; align-items: center; gap: 10px; }}
.hdr-left img {{ width: 58px; height: 58px; }}
.hdr-college {{ font-size: 12.5pt; font-weight: 700; color: #111; }}
.hdr-addr {{ font-size: 8.5pt; color: #333; line-height: 1.3; }}
.hdr-right {{ text-align: right; font-size: 8.5pt; color: #333; line-height: 1.35; }}
.center {{ text-align: center; }}
.crimson {{ color: #a51c1c; font-weight: 700; }}
.hi-red {{ color: #a51c1c; font-weight: 700; }}
.cover-dept {{ font-size: 13pt; font-weight: 700; margin-top: 22px; letter-spacing: 0.4px; }}
.cover-title {{ font-size: 15.5pt; margin: 18px 0; line-height: 1.35; text-transform: uppercase; }}
.cover-sub {{ font-size: 12.5pt; font-weight: 700; line-height: 1.7; margin: 14px 0; }}
.team-table {{ width: 78%; margin: 16px auto; border-collapse: collapse; font-size: 11.5pt; }}
.team-table td {{ padding: 6px 10px; color: #a51c1c; font-weight: 700; }}
.team-table td:last-child {{ text-align: right; }}
.cert-head {{ text-align: center; margin-top: 8px; }}
.cert-head img {{ width: 64px; height: 64px; }}
.sig-row {{ display: flex; justify-content: space-between; margin-top: 38px; font-weight: 700; font-size: 10.8pt; }}
h1.ch {{ font-size: 15pt; margin: 0 0 10px 0; border-bottom: 1.5px solid #1e3a8a; padding-bottom: 4px; color: #0f172a; }}
h2.sec {{ font-size: 12pt; color: #1e3a8a; margin: 14px 0 6px 0; }}
p {{ text-align: justify; margin: 0 0 9px 0; }}
ul {{ margin: 4px 0 10px 18px; padding: 0; }}
li {{ margin-bottom: 5px; text-align: justify; }}
table.data {{ width: 100%; border-collapse: collapse; margin: 7px 0 9px 0; font-size: 9.4pt; break-inside: avoid; }}
table.data th {{ background: #f1f5f9; border: 1px solid #475569; padding: 5px 6px; text-align: left; font-weight: 700; }}
table.data td {{ border: 1px solid #64748b; padding: 4px 6px; vertical-align: top; }}
table.data td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.deva {{ font-family: 'Nirmala UI', 'Noto Sans Devanagari', sans-serif; }}
code {{ font-family: Consolas, 'Courier New', monospace; font-size: 9.0pt; background: #f1f5f9; padding: 1px 4px; border-radius: 3px; }}
pre.codebox {{ font-family: Consolas, 'Courier New', monospace; font-size: 8.8pt; background: #f8fafc; border: 1px solid #cbd5e1; padding: 7px 9px; border-radius: 4px; line-height: 1.38; white-space: pre-wrap; }}
.fig {{ text-align: center; margin: 7px 0 9px 0; break-inside: avoid; }}
.fig img {{ max-width: 96%; border: 1px solid #cbd5e1; border-radius: 4px; }}
.figcap {{ font-size: 9.5pt; font-weight: 700; margin-top: 5px; color: #1e293b; }}
.two-col {{ display: flex; gap: 10px; align-items: flex-start; }}
.two-col > div {{ flex: 1; text-align: center; }}
.two-col img {{ width: 100%; border: 1px solid #cbd5e1; }}
.sample-box {{ border: 1.5px solid #a51c1c; background: #fffafa; padding: 8px 14px; border-radius: 4px; margin: 8px 0; font-family: 'Nirmala UI', sans-serif; font-size: 10.3pt; }}
.toc-row {{ display: flex; justify-content: space-between; padding: 7px 0; border-bottom: 1px dotted #94a3b8; font-weight: 700; }}
.ref-item {{ margin-bottom: 8px; text-align: justify; padding-left: 24px; text-indent: -24px; font-size: 10.3pt; }}
</style>
</head>
<body>

<!-- PAGE 1: COVER -->
<div class="front-page page-break">
  <div class="hdr">
    <div class="hdr-left">
      <img src="{crest_uri}" alt="RVCE">
      <div>
        <div class="hdr-college">RV College of Engineering<sup>&reg;</sup></div>
        <div class="hdr-addr">Mysore Road, RV Vidyaniketan Post,<br>Bengaluru - 560059, Karnataka, India</div>
      </div>
    </div>
    <div class="hdr-right">www.rvce.edu.in<br>Tel: +91-80-68188100<br>+91-80-68188111</div>
  </div>
  <div class="center">
    <div class="cover-dept">DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING</div>
    <div class="cover-title crimson">STATISTICAL ANALYSIS AND PREPROCESSING OF A<br>MULTI-CORPUS HINDI DATASET</div>
    <div class="cover-sub">Natural Language Processing<br>Experiential Learning<br>REPORT</div>
    <p style="text-align:center; font-style:italic; margin-top:14px;">Submitted by</p>
    <table class="team-table">
      <tr><td>[Team Member 1]</td><td>[USN 1]</td></tr>
      <tr><td>[Team Member 2]</td><td>[USN 2]</td></tr>
      <tr><td>[Team Member 3]</td><td>[USN 3]</td></tr>
      <tr><td>[Team Member 4]</td><td>[USN 4]</td></tr>
    </table>
    <p style="text-align:center; font-style:italic; margin-top:18px;">Under the guidance of</p>
    <div style="font-weight:700; margin-bottom:4px;">[Guide Name]</div>
    <div>Assistant Professor<br>Department of Computer Science and Engineering<br>RV College of Engineering</div>
    <p style="text-align:center; font-style:italic; margin-top:26px;">In partial fulfilment for the award of degree of</p>
    <div style="font-weight:700; font-size:12pt;">Bachelor of Engineering</div>
    <div>in</div>
    <div style="font-weight:700; font-size:12pt;">Department of Computer Science and Engineering</div>
    <div style="font-weight:700; font-size:12pt; margin-top:12px;">2025-2026</div>
  </div>
</div>

<!-- PAGE 2: CERTIFICATE -->
<div class="front-page page-break">
  <div class="cert-head">
    <img src="{crest_uri}" alt="RVCE"><br>
    <div style="font-size:14pt; font-weight:700;">RV College of Engineering<sup>&reg;</sup></div>
    <div class="hdr-addr">Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India</div>
    <h2 style="margin:18px 0; letter-spacing:1px;">CERTIFICATE</h2>
  </div>
  <p>Certified that the project work titled <i>Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset</i> is carried out by <b>[Team Member 1] ([USN 1])</b>, <b>[Team Member 2] ([USN 2])</b>, <b>[Team Member 3] ([USN 3])</b>, and <b>[Team Member 4] ([USN 4])</b> who are bonafide students of RV College of Engineering, Bengaluru, in partial fulfilment for the award of degree of <b>Bachelor of Engineering in Computer Science and Engineering (CSE)</b> of the Visvesvaraya Technological University, Belagavi during the academic year 2025-2026. It is certified that all corrections/suggestions indicated for the Internal Assessment have been incorporated in the report deposited in the departmental library. The report has been approved as it satisfies the academic requirements in respect of experiential learning work prescribed by the institution for the said degree.</p>
  <div class="sig-row" style="margin-top:64px;">
    <div>Signature of Guide<br><br>Guide Name:</div>
    <div style="text-align:right;">Signature of Head of the Department /<br>Program Coordinator</div>
  </div>
  <div class="center" style="font-weight:700; margin-top:70px;">External Viva</div>
  <div class="sig-row" style="margin-top:24px;">
    <div>Name of Examiners<br><br>1.<br><br>2.</div>
    <div style="text-align:right;">Signature with Date</div>
  </div>
</div>

<!-- PAGE 3: DECLARATION -->
<div class="front-page page-break">
  <div class="cert-head">
    <img src="{crest_uri}" alt="RVCE"><br>
    <div style="font-size:14pt; font-weight:700;">RV College of Engineering<sup>&reg;</sup></div>
    <div class="hdr-addr">Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India</div>
    <h2 style="margin:18px 0; letter-spacing:1px;">DECLARATION</h2>
  </div>
  <p>We, <b>[Team Member 1]</b>, <b>[Team Member 2]</b>, <b>[Team Member 3]</b>, and <b>[Team Member 4]</b>, students of Fifth semester B.E., Department of Computer Science and Engineering, RV College of Engineering, Bengaluru, hereby declare that Experiential Learning (Lab) titled &lsquo;<i>Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset</i>&rsquo; has been carried out by us and submitted in partial fulfilment for the award of degree of <b>Bachelor of Engineering in Computer Science and Engineering (CSE)</b> during the academic year 2025-26.</p>
  <p style="margin-top:14px;">We also declare that any Intellectual Property Rights generated out of this project carried out at RVCE will be the property of RV College of Engineering<sup>&reg;</sup>, Bengaluru and we will be one of the authors of the same.</p>
  <div style="margin-top:26px; font-weight:700;">Place: Bengaluru<br><br>Date:</div>
  <div class="sig-row" style="margin-top:28px;">
    <div>Name<br><br>1. [TEAM MEMBER 1] ([USN 1])<br><br>2. [TEAM MEMBER 2] ([USN 2])<br><br>3. [TEAM MEMBER 3] ([USN 3])<br><br>4. [TEAM MEMBER 4] ([USN 4])</div>
    <div style="text-align:right;">Signature</div>
  </div>
</div>

<!-- PAGE 4: ABSTRACT -->
<div class="page-break">
  <h1 class="ch">ABSTRACT</h1>
  <p>Hindi (<span class="deva">हिन्दी</span>) is an Indo-Aryan language spoken by over 600 million people globally and written in the Devanagari abugida script. Despite Hindi being the most widely spoken Indian language, single-source web-crawled corpora suffer from severe domain skew and real-world noise—including Wikipedia markup, embedded English tokens, Arabic and Devanagari numerals, URLs, and boundary punctuation (both danda <code>।</code> and period <code>.</code>) attached directly to words. Such artifacts inflate vocabulary size, distort Type-Token Ratios (TTR), and degrade downstream Natural Language Processing (NLP) models.</p>
  <p>This project designs and executes a reproducible multi-corpus acquisition, noise-auditing, cleaning, sentence segmentation, and statistical profiling pipeline over <b>{manifest['total_docs']:,} Hindi documents ({comb_val['utf8_mb']} MB; {comb_val['lines']:,} lines)</b> drawn from four complementary domains: <b>Plaintext Hindi Wikipedia</b> (10,000 encyclopedic articles), <b>AI4Bharat Sangraha</b> (10,000 curated <code>verified/hin</code> web documents), <b>AI4Bharat IndicCorp v2</b> (25,000 news and web paragraphs), and <b>CFILT IITB English–Hindi</b> (5,000 grouped formal/parallel documents totaling 50,000 sentences). Following strict UTF-8 and LF validation, a raw noise audit across {raw['total_types']:,} unique types reveals <b>{aud['attached_punctuation']['affected_types']:,}</b> types ({aud['attached_punctuation']['pct_of_raw_v']:.2f}%) with attached punctuation, <b>{aud['english_latin']['affected_types']:,}</b> types ({aud['english_latin']['pct_of_raw_v']:.2f}%) containing English/Latin letters, <b>{aud['digits_numerals']['affected_types']:,}</b> types ({aud['digits_numerals']['pct_of_raw_v']:.2f}%) containing numerals, and <b>{aud['zwj_zwnj']['affected_types']:,}</b> valid Devanagari types containing Zero-Width Joiner/Non-Joiner (ZWJ/ZWNJ) characters.</p>
  <p>A dual-output regular-expression cleaning pipeline strips URLs, non-Devanagari characters, and numerals while preserving the Devanagari Unicode block (<code>U+0900–U+097F</code>) and ZWJ/ZWNJ joiners. Cleaning removes only <b>{abs(cmp_d['tokens_change_pct']):.2f}%</b> of total tokens (from {raw['total_tokens']:,} to {clean['total_tokens']:,}) yet eliminates <b>{abs(cmp_d['types_change_pct']):.2f}%</b> of unique word types (from {raw['total_types']:,} down to {clean['total_types']:,}), lowering TTR from {raw['ttr']:.4f} to {clean['ttr']:.4f} and cutting the vocabulary required for 90% corpus coverage by <b>{abs(cmp_d['cov90_change_pct']):.2f}%</b> (from {raw['coverage']['90']['types_needed']:,} to {clean['coverage']['90']['types_needed']:,} types).</p>
  <p>Using the Indic NLP Library (<code>lang="hi"</code>) with custom abbreviation protection (preserving tokens such as <span class="deva">डॉ.</span>, <span class="deva">श्री.</span>, and <span class="deva">रु.</span>), the corpus is segmented into <b>{lengths['total_sentences']:,} sentences</b> with a mean length of {sl['mean']:.2f} words (median {sl['median']:.1f}, mode {sl['mode']}, 95th percentile {sl['p95']:.0f}). Rank-frequency analysis confirms Zipfian behavior (&alpha; &approx; {clean['zipf_alpha']:.2f}) with a heavy tail where <b>{clean['hapax_pct']:.2f}%</b> of clean types ({clean['hapax_count']:,}) are hapax legomena. Finally, comparing Python code-point length (<code>len()</code>) against Unicode grapheme clusters (<code>regex \\X</code>) demonstrates that unique Hindi types average <b>{cp['mean']:.2f}</b> code points but only <b>{ak['mean']:.2f}</b> visual <i>aksharas</i> (<b>{ratio:.2f}&times;</b> shorter), establishing the necessity of script-aware tokenization and subword modeling (BPE/SentencePiece) for Hindi NLP.</p>
</div>

<!-- PAGE 5: TABLE OF CONTENTS -->
<div class="page-break">
  <h1 class="ch center" style="border:none;">TABLE OF CONTENTS</h1>
  <div style="margin-top:24px;">
    <div class="toc-row"><span>Chapter 1: Introduction</span><span>6</span></div>
    <div class="toc-row"><span>Chapter 2: Solution Design</span><span>7</span></div>
    <div class="toc-row"><span>Chapter 3: Implementation Details</span><span>9</span></div>
    <div class="toc-row"><span>Chapter 4: Results and Discussion</span><span>10</span></div>
    <div class="toc-row"><span>Chapter 5: Conclusion and Future Scope</span><span>14</span></div>
    <div class="toc-row"><span>Chapter 6: References</span><span>15</span></div>
  </div>
</div>

<!-- CHAPTER 1 -->
<div class="page-break">
  <h1 class="ch">Chapter 1: Introduction</h1>
  <p>Natural Language Processing (NLP) systems—from statistical n-gram language models and information retrieval engines to modern transformer architectures—depend directly on the cleanliness and distributional properties of their training corpora. Before training a subword tokenizer, selecting a vocabulary budget, or configuring context window lengths, an NLP engineer must measure the empirical statistics of the target language: how fast vocabulary grows, how skewed word frequencies are, what forms of noise corrupt raw text, and how words map onto script units.</p>
  <p>Hindi (<span class="deva">हिन्दी</span>) is an Indo-Aryan language with over 600 million speakers, written in the Devanagari abugida script. Unlike isolating English or heavily agglutinative Dravidian languages, Hindi combines inflectional morphology with analytical postpositions (<span class="deva">के, में, की, से, का, को</span>) and complex auxiliary verb chains (<span class="deva">किया जा रहा है</span>). At the script level, Devanagari attaches dependent vowel signs (<i>matras</i> such as <span class="deva">ि, ी, ु, ो</span>), nasalization marks (<i>anusvara</i> <span class="deva">ं</span>, <i>candrabindu</i> <span class="deva">ँ</span>), and virama/halant (<span class="deva">◌्</span>) consonant conjuncts, meaning that a single user-perceived visual syllable (<i>akshara</i>) routinely spans three to five Unicode code points.</p>
  <p>Moreover, relying on a single corpus introduces severe domain bias: Wikipedia over-represents encyclopedic templates and citations, while web crawls over-represent conversational slang and boilerplate. Combining multiple complementary Hindi corpora—encyclopedic, curated web, news crawl, and parallel formal text—creates a far stronger foundation for general-purpose Hindi NLP, provided raw noise (markup, mixed English, numerals, and glued punctuation such as <span class="deva">है।</span> vs. <span class="deva">है</span>) is systematically audited and removed.</p>
  <h2 class="sec">Objectives:</h2>
  <ul>
    <li>Acquire and merge a <b>multi-corpus Hindi dataset</b> ({manifest['total_docs']:,} documents, {comb_val['utf8_mb']} MB) spanning Hindi Wikipedia, AI4Bharat Sangraha (<code>verified/hin</code>), AI4Bharat IndicCorp v2 (<code>hi-1</code>), and CFILT IITB English–Hindi (<code>hi</code>), with strict UTF-8 and LF validation.</li>
    <li>Perform a quantitative <b>noise audit</b> across four categories—attached punctuation, English/Latin tokens, ASCII/Devanagari numerals, and ZWJ/ZWNJ joiners—both globally and per source domain.</li>
    <li>Design a <b>dual-output regex cleaning pipeline</b> yielding a clean word-level corpus (<code>hindi_clean_words.txt</code>) and a punctuation-preserving corpus (<code>hindi_clean_for_sentences.txt</code>).</li>
    <li>Compare core lexical statistics before and after cleaning: total tokens (<i>N</i>), unique types (<i>V</i>), Type-Token Ratio (TTR), hapax legomena (<i>f</i> = 1), top frequent words, and vocabulary coverage thresholds (10% to 99%).</li>
    <li>Segment cleaned paragraphs into sentences using Indic NLP (<code>lang="hi"</code>) augmented with Hindi abbreviation protection, and profile sentence-length distributions.</li>
    <li>Quantify the divergence between naive Unicode code-point length (<code>len()</code>) and visual Devanagari <i>akshara</i> length (<code>regex \\X</code>), and visualize Zipf&rsquo;s Law, coverage curves, length histograms, and cross-corpus metrics.</li>
  </ul>
</div>

<!-- CHAPTER 2 -->
<div class="page-break">
  <h1 class="ch">Chapter 2: Solution Design</h1>
  <h2 class="sec">2.1. System Architecture</h2>
  <p>The project is structured as a modular, memory-bounded streaming pipeline capable of profiling multi-domain Hindi corpora efficiently on both local Python environments and Google Colab. Raw documents from four distinct sources are ingested to disk, validated for UTF-8 and LF integrity, audited in their raw state, and routed through a dual-branch cleaning stage that feeds two independent analytical tracks: word-level lexical/script profiling and sentence-level segmentation.</p>
  <div class="fig">
    <img src="{fig0_arch_uri}" alt="Architecture Diagram">
    <div class="figcap">Fig. 1. End-to-End Multi-Corpus Hindi Acquisition, Cleaning, and Statistical Profiling Pipeline</div>
  </div>
  <h2 class="sec">2.2. Multi-Corpus Acquisition and Encoding Validation</h2>
  <p>To eliminate single-source bias, four complementary corpora are unified into <code>hindi_raw.txt</code> while retaining per-source copies under <code>corpus_sources/</code>: (1) <b>Plaintext Hindi Wikipedia</b> (10,000 articles from local gzip dump, encyclopedic register), (2) <b>AI4Bharat Sangraha</b> (10,000 curated <code>verified/hin</code> web documents), (3) <b>AI4Bharat IndicCorp v2</b> (25,000 <code>hi-1</code> news and web crawl paragraphs), and (4) <b>CFILT IITB En–Hi</b> (5,000 grouped documents of 10 Hindi parallel sentences each, covering UI localization, formal, and literary text). Strict UTF-8 decoding (equivalent to <code>iconv -f UTF-8 -t UTF-8</code>), BOM inspection, CRLF-to-LF normalization (<code>dos2unix</code>), and baseline line/word/byte counts (<code>wc</code>) are recorded before any NLP analysis.</p>
  <h2 class="sec">2.3. Noise Audit and Dual-Output Cleaning Strategy</h2>
  <p>Word-frequency profiling and sentence segmentation impose conflicting punctuation constraints: stripping <i>danda</i> (<code>।</code>) and periods (<code>.</code>) is essential to merge <span class="deva">है।</span>, <span class="deva">है,</span>, and <span class="deva">है.</span> into <span class="deva">है</span> during vocabulary counting, yet stripping those boundary markers destroys sentence breaks. Accordingly, the cleaning stage generates two synchronized files in a single streaming pass:</p>
  <ul>
    <li><b>URL and E-mail Removal:</b> Compiled regex strips <code>http://</code>, <code>https://</code>, <code>www.</code>, and email tokens before character filtering.</li>
    <li><b>Sentence-Preserving Output (<code>hindi_clean_for_sentences.txt</code>):</b> Retains the Devanagari Unicode block (<code>U+0900–U+097F</code>, which includes <i>danda</i> <code>।</code> and <i>double danda</i> <code>॥</code>), ZWJ/ZWNJ (<code>U+200C–U+200D</code>), whitespace, and Western boundary markers (<code>. ? ! |</code>).</li>
    <li><b>Word-Only Output (<code>hindi_clean_words.txt</code>):</b> Excludes Devanagari <i>danda</i>/<i>double danda</i> (<code>U+0964–U+0965</code>), Devanagari numerals (<code>U+0966–U+096F</code>), abbreviation sign (<code>U+0970</code>), and all ASCII punctuation/Latin/digits, keeping strictly Devanagari letters/matras (<code>U+0901–U+0963</code>, <code>U+0971–U+097F</code>) and ZWJ/ZWNJ joiners.</li>
  </ul>
</div>

<div class="page-break">
  <h2 class="sec">2.4. Abbreviation-Protected Sentence Segmentation</h2>
  <p>Standard punctuation splitters misinterpret periods inside common Hindi and English abbreviations—such as <span class="deva">डॉ.</span> (Dr.), <span class="deva">श्री.</span> (Sri), <span class="deva">श्रीमती.</span> (Smt.), <span class="deva">प्रो.</span> (Prof.), <span class="deva">नं.</span> (No.), <span class="deva">कि.</span> (km/approx.), <span class="deva">वि.</span>, <span class="deva">ई.</span> (CE), <span class="deva">ई.पू.</span> (BCE), <span class="deva">पृ.</span> (page), <span class="deva">सं.</span> (number), <span class="deva">रु.</span> (Rupees), <span class="deva">स्व.</span>, <span class="deva">पं.</span>, and <span class="deva">मा.</span>—as sentence boundaries. Prior to invoking <code>indicnlp.tokenize.sentence_tokenize.sentence_split(..., lang="hi")</code>, abbreviations are sorted longest-first (so <code>ई.पू.</code> matches before <code>ई.</code>), masked with unique placeholders (<code>__ABBR0__</code>–<code>__ABBR22__</code>), and restored post-split. Fragments shorter than two Devanagari words are filtered out.</p>
  <h2 class="sec">2.5. Statistical Laws and Script-Aware Length Modeling</h2>
  <p>For both raw and cleaned corpora, the analyzer measures total tokens <i>N</i>, unique types <i>V</i>, Type-Token Ratio (TTR = <i>V</i>/<i>N</i>), hapax legomena (<i>f</i> = 1), and cumulative coverage thresholds from 10% to 99%. Zipf&rsquo;s Law models rank-frequency decay as <i>f</i>(<i>r</i>) &prop; 1 / <i>r</i><sup>&alpha;</sup>, fitted via ordinary least squares on log<sub>10</sub>(rank) vs. log<sub>10</sub>(frequency).</p>
  <p>To measure Hindi word length faithfully, Python&rsquo;s built-in <code>len(word)</code> (UTF-32 Unicode code points) is contrasted against Unicode Standard Annex #29 extended grapheme clusters via <code>regex.findall(r"\X", word)</code>. Figure 2 illustrates why naive code-point counting overstates the length of <span class="deva">हिन्दी</span> by 3&times; (6 code points vs. 2 visual <i>aksharas</i>).</p>
  <div class="fig">
    <img src="{fig0_ak_uri}" alt="Code Points vs Aksharas">
    <div class="figcap">Fig. 2. Unicode Code Points vs. Extended Grapheme Clusters (\X) for Hindi Word &ldquo;<span class="deva">हिन्दी</span>&rdquo;</div>
  </div>
  <h2 class="sec">2.6. Data Structures and Computational Complexity</h2>
  <table class="data">
    <thead><tr><th>Stage / Component</th><th>Data Structure / Algorithm</th><th>Time Complexity</th><th>Purpose in Pipeline</th></tr></thead>
    <tbody>
      <tr><td>Multi-Corpus Ingestion</td><td>Buffered streaming I/O &amp; PyArrow batches</td><td>O(<i>N</i>)</td><td>Merge {manifest['total_docs']:,} docs in O(1) memory</td></tr>
      <tr><td>Frequency Counting</td><td><code>collections.Counter</code> (hash map)</td><td>O(<i>N</i>) avg.</td><td>Count {raw['total_tokens']/1e6:.2f}M raw / {clean['total_tokens']/1e6:.2f}M clean tokens</td></tr>
      <tr><td>Zipf &amp; Coverage Ranking</td><td>Timsort (<code>most_common()</code>)</td><td>O(<i>V</i> log <i>V</i>)</td><td>Sort {clean['total_types']:,} types &amp; fit log-log &alpha;</td></tr>
      <tr><td>Dual Text Cleaning</td><td>Pre-compiled DFA/NFA Regex</td><td>O(<i>C</i>) chars</td><td>Single-pass URL, script &amp; space cleanup</td></tr>
      <tr><td>Sentence Segmentation</td><td>Longest-first placeholder map + Indic NLP</td><td>O(<i>C</i>) chars</td><td>Split {comb_val['lines']:,} lines into {lengths['total_sentences']:,} sentences</td></tr>
      <tr><td>Akshara Measurement</td><td><code>regex.findall(r"\X", w)</code> + NumPy</td><td>O(&Sigma; |<i>w</i>|) over <i>V</i></td><td>Compare code points vs. grapheme clusters</td></tr>
    </tbody>
  </table>
</div>

<!-- CHAPTER 3 -->
<div class="page-break">
  <h1 class="ch">Chapter 3: Implementation Details</h1>
  <h2 class="sec">3.1. Environment and Technology Stack</h2>
  <p>The modular pipeline (<code>step1_ingest_corpora.py</code> through <code>step6_generate_plots.py</code>) and its companion Google Colab notebook (<code>Hindi_NLP_Phase1.ipynb</code>) were implemented in Python 3.12. Table 1 summarizes the software stack.</p>
  <table class="data">
    <thead><tr><th>Category</th><th>Library / Tool</th><th>Role in Implementation</th></tr></thead>
    <tbody>
      <tr><td>Dataset Ingestion</td><td><code>huggingface_hub</code>, <code>pyarrow</code>, <code>requests</code></td><td>Stream &amp; parse Wikipedia gzip, Sangraha, IndicCorp v2, IITB En–Hi</td></tr>
      <tr><td>Encoding Validation</td><td>Python strict UTF-8 / <code>file</code>, <code>wc</code>, <code>dos2unix</code>, <code>iconv</code></td><td>UTF-8 verification, BOM/CRLF&rarr;LF normalization, baseline counts</td></tr>
      <tr><td>Hindi NLP</td><td><code>indic-nlp-library</code> (0.92)</td><td>Devanagari-aware sentence segmentation (<code>lang="hi"</code>)</td></tr>
      <tr><td>Unicode Graphemes</td><td><code>regex</code> (<code>\X</code>)</td><td>UAX #29 extended grapheme cluster counting for Hindi <i>aksharas</i></td></tr>
      <tr><td>Statistics &amp; Arrays</td><td><code>collections.Counter</code>, <code>numpy</code>, <code>scipy.stats</code></td><td>Token/type counts, Zipf OLS fit, mean, median, mode, percentiles</td></tr>
      <tr><td>Visualization &amp; Export</td><td><code>matplotlib</code>, <code>seaborn</code>, <code>python-pptx</code>, <code>python-docx</code></td><td>High-DPI diagnostic plots, editable PPTX/DOCX, Edge PDF rendering</td></tr>
    </tbody>
  </table>
  <h2 class="sec">3.2. Multi-Corpus Ingestion &amp; Encoding Verification</h2>
  <p><code>step1_ingest_corpora.py</code> streams 10,000 Wikipedia articles from <code>hindi-wiki/data/hiwiki_01_of_01.txt.gz</code>, 25,000 news/web paragraphs from <code>ai4bharat/IndicCorpV2</code> (<code>data/hi-1.txt</code>), 5,000 grouped formal/parallel documents (50,000 sentences) from <code>cfilt/iitb-english-hindi</code>, and 10,000 curated documents from <code>ai4bharat/sangraha</code> (<code>verified/hin</code>). <code>step2_validate_encoding.py</code> verifies strict UTF-8 decoding with zero malformed sequences, confirming {comb_val['lines']:,} lines, {comb_val['whitespace_words']:,} whitespace words, and {comb_val['utf8_bytes']:,} bytes ({comb_val['utf8_mb']} MB).</p>
  <h2 class="sec">3.3. Corpus Profiling &amp; Noise Audit Implementation</h2>
  <p><code>step3_noise_audit_and_clean.py</code> scans the raw vocabulary using four compiled audit patterns—attached punctuation, Latin letters (<code>[A-Za-z]</code>), numerals (<code>[0-9\\u0966-\\u096F]</code>), and ZWJ/ZWNJ joiners (<code>[\\u200C\\u200D]</code>)—and applies the dual-output cleaning patterns below in one streaming pass:</p>
<pre class="codebox">URL_RE         = re.compile(r"https?://\\S+|www\\.\\S+|\\S+@\\S+")
KEEP_SENT_RE   = re.compile(r"[^\\u0900-\\u097F\\u200C\\u200D\\s.?!|]")
KEEP_WORDS_RE  = re.compile(r"[^\\u0901-\\u0963\\u0971-\\u097F\\u200C\\u200D\\s]")
MULTI_SPACE_RE = re.compile(r"\\s+")</pre>
  <h2 class="sec">3.4. Segmentation, Akshara Extraction &amp; Visualization</h2>
  <p><code>step4_lexical_and_zipf_analysis.py</code> profiles raw vs. clean tokens globally and per source, saving Zipf exponents and coverage curves. <code>step5_segment_and_lengths.py</code> masks 23 Hindi/English abbreviations, runs <code>sentence_split(..., lang="hi")</code>, filters fragments &lt; 2 words to emit {lengths['total_sentences']:,} sentences, and evaluates <code>len(w)</code> vs. <code>len(regex.findall(r"\\X", w))</code> over all {clean['total_types']:,} unique types. <code>step6_generate_plots.py</code> renders the 2&times;2 diagnostic figure, individual panels, and the cross-corpus domain comparison chart.</p>
</div>

<!-- CHAPTER 4 -->
<div class="page-break">
  <h1 class="ch">Chapter 4: Results and Discussion</h1>
  <h2 class="sec">4.1. Raw Corpus Noise Audit</h2>
  <p>Profiling the {manifest['total_docs']:,} raw multi-corpus documents ({raw['total_tokens']:,} tokens; {raw['total_types']:,} unique types) uncovered substantial vocabulary fragmentation. Table 2 details the four audited noise categories.</p>
  <table class="data">
    <thead><tr><th>Noise Category</th><th>Affected Types</th><th>% of Raw <i>V</i></th><th>Representative Examples &amp; Action Taken</th></tr></thead>
    <tbody>
      <tr><td>Attached Punctuation</td><td class="num hi-red">{aud['attached_punctuation']['affected_types']:,}</td><td class="num">{aud['attached_punctuation']['pct_of_raw_v']:.2f}%</td><td class="deva">है।, हैं।, है,, था।, है. &mdash; Stripped in word file</td></tr>
      <tr><td>English / Latin Letters</td><td class="num">{aud['english_latin']['affected_types']:,}</td><td class="num">{aud['english_latin']['pct_of_raw_v']:.2f}%</td><td>of, the, and, s, in, ISBN &mdash; Removed</td></tr>
      <tr><td>Digits / Numerals</td><td class="num">{aud['digits_numerals']['affected_types']:,}</td><td class="num">{aud['digits_numerals']['pct_of_raw_v']:.2f}%</td><td class="deva">1, 2, 10, 3, 5 &amp; Devanagari ०–९ &mdash; Removed</td></tr>
      <tr><td>ZWJ / ZWNJ Joiners</td><td class="num">{aud['zwj_zwnj']['affected_types']:,}</td><td class="num">{aud['zwj_zwnj']['pct_of_raw_v']:.2f}%</td><td class="deva">सन्‌, राज्‍य, उन्‍होंने, दिल्‍ली &mdash; <b>Preserved</b></td></tr>
    </tbody>
  </table>
  <p>Over one-third (<b>{aud['attached_punctuation']['pct_of_raw_v']:.2f}%</b>) of all raw unique types carried glued punctuation (both Hindi <i>danda</i> <code>।</code> and ASCII <code>.</code>/<code>,</code>), splitting identical words into multiple spurious dictionary keys. Mixed English tokens accounted for {aud['english_latin']['pct_of_raw_v']:.2f}% of types, while {aud['zwj_zwnj']['affected_types']:,} legitimate Devanagari words relied on <code>U+200C</code>/<code>U+200D</code> joiners for half-form conjunct rendering.</p>

  <h2 class="sec">4.2. Multi-Corpus Cross-Domain Comparison</h2>
  <p>Evaluating the four constituent corpora individually highlights why multi-corpus blending matters for robust Hindi NLP (Table 3 &amp; Figure 3).</p>
  <table class="data">
    <thead><tr><th>Corpus Source</th><th>Domain</th><th>Docs</th><th>Raw Tokens</th><th>Clean Tokens</th><th>Clean Types</th><th>Clean TTR</th><th>Punct Noise %</th></tr></thead>
    <tbody>{src_rows_html}</tbody>
  </table>
  <div class="fig">
    <img src="{fig5_cmp_uri}" alt="Multi-Corpus Comparison">
    <div class="figcap">Fig. 3. Cross-Domain Comparison of Clean Token Volume, TTR Reduction, and Raw Noise Across Four Hindi Corpora</div>
  </div>
</div>

<div class="page-break">
  <h2 class="sec">4.3. Before vs. After Cleaning Comparison</h2>
  <p>Table 4 compares the unified multi-corpus metrics before and after cleaning. Removing just <b>{abs(cmp_d['tokens_change_pct']):.2f}%</b> of running tokens eliminated <b>{abs(cmp_d['types_change_pct']):.2f}%</b> of unique types ({cmp_d['types_removed']:,} noisy types purged), confirming that markup, numerals, and glued punctuation concentrate heavily in the low-frequency tail.</p>
  <table class="data">
    <thead><tr><th>Corpus Metric</th><th>Raw Corpus</th><th>Clean Corpus</th><th>Change (%)</th></tr></thead>
    <tbody>
      <tr><td>Total Tokens (<i>N</i>)</td><td class="num">{raw['total_tokens']:,}</td><td class="num">{clean['total_tokens']:,}</td><td class="num">{cmp_d['tokens_change_pct']:+.2f}%</td></tr>
      <tr><td>Total Unique Types (<i>V</i>)</td><td class="num">{raw['total_types']:,}</td><td class="num hi-red">{clean['total_types']:,}</td><td class="num hi-red">{cmp_d['types_change_pct']:+.2f}%</td></tr>
      <tr><td>Type-Token Ratio (TTR)</td><td class="num">{raw['ttr']:.6f}</td><td class="num hi-red">{clean['ttr']:.6f}</td><td class="num">{cmp_d['ttr_change_pct']:+.2f}%</td></tr>
      <tr><td>Hapax Legomena (<i>f</i> = 1)</td><td class="num">{raw['hapax_count']:,} ({raw['hapax_pct']:.2f}%)</td><td class="num hi-red">{clean['hapax_count']:,} ({clean['hapax_pct']:.2f}%)</td><td class="num">{cmp_d['hapax_change_pct']:+.2f}%</td></tr>
      <tr><td>Types for 50% Coverage</td><td class="num">{raw['coverage']['50']['types_needed']:,}</td><td class="num">{clean['coverage']['50']['types_needed']:,}</td><td class="num">{cmp_d['cov50_change_pct']:+.2f}%</td></tr>
      <tr><td>Types for 90% Coverage</td><td class="num">{raw['coverage']['90']['types_needed']:,}</td><td class="num hi-red">{clean['coverage']['90']['types_needed']:,}</td><td class="num hi-red">{cmp_d['cov90_change_pct']:+.2f}%</td></tr>
      <tr><td>Types for 95% Coverage</td><td class="num">{raw['coverage']['95']['types_needed']:,}</td><td class="num hi-red">{clean['coverage']['95']['types_needed']:,}</td><td class="num hi-red">{cmp_d['cov95_change_pct']:+.2f}%</td></tr>
    </tbody>
  </table>

  <h2 class="sec">4.4. Top Frequent Words: Effect of Cleaning</h2>
  <p>Table 5 presents the top 10 most frequent types before and after cleaning. In the raw corpus, <span class="deva">है।</span> (rank 8; 158,820 occurrences) split the copula <span class="deva">है</span> away from its bare form (rank 11; {hai_raw_freq:,}), while Wikipedia markup tokens <code>==</code> (rank 16; 60,600), <code>*</code> (rank 19; 55,787), and <code>===</code> (rank 23; 48,832) polluted the top-25 list. Cleaning merged <span class="deva">है।</span>, <span class="deva">है,</span>, and <span class="deva">है.</span> back into <span class="deva">है</span>, elevating its count to <b>{hai_clean_freq:,} (+{hai_jump}%)</b> and promoting it to rank 3. All top-10 clean tokens are closed-class Hindi postpositions, auxiliaries, and conjunctions, forming an empirical Hindi stop-word list.</p>
  <table class="data">
    <thead><tr><th>Rank</th><th>Raw Type</th><th>Raw Freq</th><th>Clean Type</th><th>English Gloss</th><th>Clean Freq</th></tr></thead>
    <tbody>{top10_rows}</tbody>
  </table>
</div>

<div class="page-break">
  <h2 class="sec">4.5. Zipf&rsquo;s Law and Vocabulary Coverage Analysis</h2>
  <p>Figure 4 (left) plots word rank against frequency on log–log axes for the cleaned multi-corpus Hindi dataset, demonstrating a power-law decay with fitted exponent <b>&alpha; &approx; {clean['zipf_alpha']:.2f}</b> and the finite-sample stepped plateau at <i>f</i> = 1, 2, 3. Figure 4 (right) and Table 6 quantify cumulative coverage: just <b>{clean['coverage']['50']['types_needed']:,}</b> types ({clean['coverage']['50']['pct_of_types']:.2f}% of <i>V</i>) cover 50% of all running tokens, whereas 95% coverage requires <b>{clean['coverage']['95']['types_needed']:,}</b> types and 99% coverage requires <b>{clean['coverage']['99']['types_needed']:,}</b> types ({clean['coverage']['99']['pct_of_types']:.2f}% of <i>V</i>), underscoring why subword tokenization (BPE/SentencePiece) is indispensable.</p>
  <div class="two-col">
    <div><img src="{fig1_zipf_uri}" alt="Zipf Law"><div class="figcap">Fig. 4. Zipf&rsquo;s Law (Log–Log Rank vs. Frequency)</div></div>
    <div><img src="{fig2_cov_uri}" alt="Coverage Curve"><div class="figcap">Fig. 5. Clean Corpus Coverage Curve (Log Scale)</div></div>
  </div>
  <table class="data">
    <thead><tr><th>Coverage Target</th><th>Raw Types Needed</th><th>% of Raw <i>V</i></th><th>Clean Types Needed</th><th>% of Clean <i>V</i></th></tr></thead>
    <tbody>{cov_rows}</tbody>
  </table>
  <h2 class="sec">4.6. Sentence Segmentation and Length Distributions</h2>
  <p>Abbreviation-protected Indic NLP segmentation extracted <b>{lengths['total_sentences']:,} clean Hindi sentences</b> (~{lengths['total_sentences']/manifest['total_docs']:.1f} sentences per document). Representative output:</p>
  <div class="sample-box"><ul>{sample_sents_html}</ul></div>
</div>

<div class="page-break">
  <p>Figures 6 and 7 and Table 7 report sentence and word length distributions. Hindi sentences average <b>{sl['mean']:.2f} words</b> (median {sl['median']:.1f}, mode {sl['mode']}, 95th percentile {sl['p95']:.0f})—noticeably longer in whitespace-word count than Dravidian languages like Kannada (mean 10.57 words) because Hindi expresses grammatical case through separate postpositions (<span class="deva">के, में, से, को</span>) rather than agglutinated suffixes. Across all {clean['total_types']:,} unique clean types, naive code-point length averages <b>{cp['mean']:.2f}</b> (95th pct {cp['p95']:.0f}), whereas visual <i>akshara</i> length via <code>\X</code> averages only <b>{ak['mean']:.2f}</b> (95th pct {ak['p95']:.0f}), exposing a <b>{ratio:.2f}&times;</b> length inflation under <code>len()</code>.</p>
  <div class="two-col">
    <div><img src="{fig3_sent_uri}" alt="Sentence Length"><div class="figcap">Fig. 6. Sentence Length Distribution (&le; 99th Percentile)</div></div>
    <div><img src="{fig4_word_uri}" alt="Word Length"><div class="figcap">Fig. 7. Word Length: Unicode Code Points vs. Aksharas</div></div>
  </div>
  <table class="data">
    <thead><tr><th>Distribution Metric</th><th>Mean</th><th>Median</th><th>Mode</th><th>Std Dev</th><th>Min / Max</th><th>95th %ile</th></tr></thead>
    <tbody>
      <tr><td>Sentence Length (Words)</td><td class="num">{sl['mean']:.2f}</td><td class="num">{sl['median']:.2f}</td><td class="num">{sl['mode']}</td><td class="num">{sl['std']:.2f}</td><td class="num">{sl['min']} / {sl['max']:,}</td><td class="num">{sl['p95']:.2f}</td></tr>
      <tr><td>Word Length (Unicode Code Points)</td><td class="num">{cp['mean']:.2f}</td><td class="num">{cp['median']:.2f}</td><td class="num">{cp['mode']}</td><td class="num">{cp['std']:.2f}</td><td class="num">{cp['min']} / {cp['max']}</td><td class="num">{cp['p95']:.2f}</td></tr>
      <tr><td>Word Length (Visual Aksharas <code>\X</code>)</td><td class="num hi-red">{ak['mean']:.2f}</td><td class="num hi-red">{ak['median']:.2f}</td><td class="num hi-red">{ak['mode']}</td><td class="num">{ak['std']:.2f}</td><td class="num">{ak['min']} / {ak['max']}</td><td class="num hi-red">{ak['p95']:.2f}</td></tr>
    </tbody>
  </table>
  <h2 class="sec">4.7. Edge Cases Handled</h2>
  <table class="data">
    <thead><tr><th>Edge Case</th><th>Observed Issue in Raw Corpus</th><th>NLP Pipeline Handling</th></tr></thead>
    <tbody>
      <tr><td>Hindi &amp; English Abbreviations</td><td>Periods in <span class="deva">डॉ., श्री., ई.पू., रु.</span> trigger false breaks</td><td>Longest-first masking to <code>__ABBRn__</code> before <code>sentence_split</code></td></tr>
      <tr><td>ZWJ / ZWNJ Joiners</td><td>Naive stripping breaks {aud['zwj_zwnj']['affected_types']:,} valid forms (<span class="deva">सन्‌, राज्‍य</span>)</td><td>Explicitly whitelisted <code>U+200C–U+200D</code> in both regexes</td></tr>
      <tr><td>Devanagari Script Digits</td><td>Numerals <span class="deva">०–९</span> lie inside <code>U+0900–U+097F</code></td><td>Excluded <code>U+0964–U+0970</code> in word-level regex</td></tr>
      <tr><td>Wikipedia &amp; UI Markup</td><td><code>==</code>, <code>*</code>, <code>(_</code>, <code>s</code> distort top-25 ranks</td><td>Stripped completely via Devanagari-only word filter</td></tr>
      <tr><td>Extreme Sentence Outliers</td><td>Max sentence length {sl['max']:,} words compresses bins</td><td>Histogram clipped at 99th pct ({sl['p99']:.0f}) while keeping exact stats</td></tr>
      <tr><td>Single-Token Fragments</td><td>Stray punctuation/tokens after sentence split</td><td>Filtered out by enforcing &ge; 2 Devanagari words</td></tr>
    </tbody>
  </table>
</div>

<!-- CHAPTER 5 -->
<div class="page-break">
  <h1 class="ch">Chapter 5: Conclusion and Future Scope</h1>
  <p>This experiential learning project successfully designed and executed an end-to-end statistical profiling and preprocessing pipeline across <b>{manifest['total_docs']:,} Hindi documents</b> ({raw['total_tokens']:,} raw tokens) unified from four distinct domains: Plaintext Hindi Wikipedia, AI4Bharat Sangraha (<code>verified/hin</code>), AI4Bharat IndicCorp v2 (<code>hi-1</code>), and CFILT IITB English–Hindi. By systematically auditing raw noise, applying dual-purpose regex cleaning, performing abbreviation-protected Indic NLP sentence segmentation, and contrasting Unicode code points against visual <i>aksharas</i>, the pipeline yields four actionable findings for Hindi NLP engineering:</p>
  <p>First, targeted regex cleaning sacrifices only <b>{abs(cmp_d['tokens_change_pct']):.2f}%</b> of total tokens while purging <b>{abs(cmp_d['types_change_pct']):.2f}%</b> of unique word types and reducing the 90%-coverage vocabulary by <b>{abs(cmp_d['cov90_change_pct']):.2f}%</b>, proving how heavily web and markup noise inflates raw dictionaries. Second, the cleaned multi-corpus vocabulary obeys Zipf&rsquo;s Law (&alpha; &approx; {clean['zipf_alpha']:.2f}) with a <b>{clean['hapax_pct']:.2f}%</b> hapax legomena rate and requires {clean['coverage']['99']['types_needed']:,} types for 99% coverage, establishing a quantitative case for subword tokenization (BPE/SentencePiece). Third, cleaned Hindi sentences average <b>{sl['mean']:.2f} words</b> (95th percentile {sl['p95']:.0f}), informing compact transformer sequence budgets. Fourth, naive <code>len()</code> overstates visual Hindi <i>akshara</i> length by <b>{ratio:.2f}&times;</b> ({cp['mean']:.2f} vs. {ak['mean']:.2f}), highlighting the need for grapheme-cluster-aware text processing in Devanagari.</p>
  <h2 class="sec">Future Scope:</h2>
  <ul>
    <li><b>Subword Tokenizer Benchmarking:</b> Train BPE, WordPiece, and Unigram SentencePiece tokenizers (8k–64k vocab) on <code>hindi_clean_words.txt</code> and compare token fertility, compression ratio, and OOV rate across all four domains.</li>
    <li><b>Hindi Morphological Analysis &amp; Lemmatization:</b> Measure how much of the {clean['hapax_pct']:.2f}% hapax tail collapses when Hindi inflectional verb and noun endings are lemmatized.</li>
    <li><b>Parametric Zipf–Mandelbrot &amp; Heaps&rsquo; Law Fitting:</b> Fit vocabulary growth curves (<i>V</i>(<i>N</i>) = <i>K N</i><sup>&beta;</sup>) separately for Wikipedia, Sangraha, IndicCorp v2, and formal parallel text.</li>
    <li><b>Downstream Language Modeling:</b> Train Kneser-Ney n-gram and lightweight transformer language models on the {lengths['total_sentences']:,} clean Hindi sentences to quantify perplexity gains from cleaning.</li>
    <li><b>MinHash/LSH Deduplication:</b> Incorporate near-duplicate document filtering across the merged corpora before Phase-2 pretraining.</li>
  </ul>
</div>

<!-- CHAPTER 6: REFERENCES -->
<div>
  <h1 class="ch">Chapter 6: References</h1>
  <div class="ref-item">[1] G. K. Zipf, <i>Human Behavior and the Principle of Least Effort: An Introduction to Human Ecology</i>. Cambridge, MA: Addison-Wesley, 1949.</div>
  <div class="ref-item">[2] M. S. U. H. Khan, P. Mehta, A. Sankar, U. Kumaravelan, S. Doddapaneni, G. B., V. Balan, S. Jain, A. Kunchukuttan, P. Kumar, R. Dabre, and M. M. Khapra, &ldquo;IndicLLMSuite: A Blueprint for Creating Pre-training and Fine-Tuning Datasets for Indian Languages,&rdquo; in <i>Proc. 62nd Annual Meeting of the Association for Computational Linguistics (ACL)</i>, 2024.</div>
  <div class="ref-item">[3] D. Kakwani, A. Kunchukuttan, S. Golla, G. N. C., A. Bhattacharyya, M. M. Khapra, and P. Kumar, &ldquo;IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual Language Models for Indian Languages,&rdquo; in <i>Findings of EMNLP</i>, 2020.</div>
  <div class="ref-item">[4] A. Kunchukuttan, P. Mehta, and P. Bhattacharyya, &ldquo;The IIT Bombay English–Hindi Parallel Corpus,&rdquo; in <i>Proc. 11th International Conference on Language Resources and Evaluation (LREC)</i>, 2018.</div>
  <div class="ref-item">[5] A. Kunchukuttan, &ldquo;The IndicNLP Library,&rdquo; [Online]. Available: https://github.com/anoopkunchukuttan/indic_nlp_library. [Accessed: 2026].</div>
  <div class="ref-item">[6] Unicode Consortium, &ldquo;Unicode Standard Annex #29: Unicode Text Segmentation,&rdquo; Unicode Technical Report, [Online]. Available: https://unicode.org/reports/tr29/. [Accessed: 2026].</div>
  <div class="ref-item">[7] D. Jurafsky and J. H. Martin, <i>Speech and Language Processing</i>, 3rd ed. (draft), Stanford University, 2024.</div>
  <div class="ref-item">[8] Q. Lhoest et al., &ldquo;Datasets: A Community Library for Natural Language Processing,&rdquo; in <i>Proc. EMNLP (System Demonstrations)</i>, 2021, pp. 175–184.</div>
  <div class="ref-item">[9] G. Herdan, <i>Type-Token Mathematics: A Textbook of Mathematical Linguistics</i>. The Hague: Mouton, 1960.</div>
  <div class="ref-item">[10] T. Kudo and J. Richardson, &ldquo;SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing,&rdquo; in <i>Proc. EMNLP (System Demonstrations)</i>, 2018, pp. 66–71.</div>
</div>

</body>
</html>"""


def build_docx_report(manifest, val, noise, lex, lengths, out_path: Path):
    raw = lex["raw"]
    clean = lex["clean"]
    cmp_d = lex["comparison"]
    aud = noise["combined_audit"]["categories"]
    comb_val = val["combined"]
    sl = lengths["sentence_length_words"]
    cp = lengths["word_length_codepoints"]
    ak = lengths["word_length_aksharas"]
    ratio = lengths["codepoint_to_akshara_ratio"]

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)

    def add_centered(text, size=12, bold=False, italic=False, color=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        if color:
            r.font.color.rgb = color
        return p

    # Cover Page
    if (ASSETS_DIR / "rvce_crest.png").exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(ASSETS_DIR / "rvce_crest.png"), width=Inches(0.9))

    add_centered("RV College of Engineering®", 14, bold=True)
    add_centered("Mysore Road, RV Vidyaniketan Post, Bengaluru - 560059, Karnataka, India", 9)
    add_centered("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 13, bold=True)
    add_centered(
        "STATISTICAL ANALYSIS AND PREPROCESSING OF A\nMULTI-CORPUS HINDI DATASET",
        15,
        bold=True,
        color=RGBColor(165, 28, 28),
    )
    add_centered("Natural Language Processing\nExperiential Learning\nREPORT", 12, bold=True)
    add_centered("Submitted by", 11, italic=True)
    for i in range(1, 5):
        add_centered(f"[Team Member {i}]          [USN {i}]", 11, bold=True, color=RGBColor(165, 28, 28))
    add_centered("Under the guidance of\n[Guide Name]\nAssistant Professor, Dept. of CSE, RV College of Engineering", 11, italic=True)
    add_centered("In partial fulfilment for the award of degree of Bachelor of Engineering in CSE\n2025-2026", 11, bold=True)
    doc.add_page_break()

    # Certificate & Declaration
    add_centered("CERTIFICATE", 14, bold=True)
    doc.add_paragraph(
        "Certified that the project work titled Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset "
        "is carried out by [Team Member 1] ([USN 1]), [Team Member 2] ([USN 2]), [Team Member 3] ([USN 3]), and "
        "[Team Member 4] ([USN 4]) of RV College of Engineering, Bengaluru, during the academic year 2025-2026."
    )
    doc.add_page_break()

    add_centered("DECLARATION", 14, bold=True)
    doc.add_paragraph(
        "We, [Team Member 1], [Team Member 2], [Team Member 3], and [Team Member 4], students of Fifth semester B.E., "
        "Department of Computer Science and Engineering, RV College of Engineering, Bengaluru, hereby declare that "
        "Experiential Learning (Lab) titled 'Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset' "
        "has been carried out by us during 2025-26."
    )
    doc.add_page_break()

    # Abstract
    doc.add_heading("ABSTRACT", level=1)
    doc.add_paragraph(
        f"This project designs and executes a reproducible multi-corpus acquisition, noise-auditing, cleaning, "
        f"sentence segmentation, and statistical profiling pipeline on {manifest['total_docs']:,} Hindi documents "
        f"({comb_val['utf8_mb']} MB; {comb_val['lines']:,} lines) drawn from Hindi Wikipedia, AI4Bharat Sangraha "
        f"(verified/hin), AI4Bharat IndicCorp v2 (hi-1), and CFILT IITB English-Hindi. Cleaning removes {abs(cmp_d['tokens_change_pct']):.2f}% "
        f"of tokens ({raw['total_tokens']:,} -> {clean['total_tokens']:,}) while eliminating {abs(cmp_d['types_change_pct']):.2f}% "
        f"of unique types ({raw['total_types']:,} -> {clean['total_types']:,}), cutting 90%-coverage types by {abs(cmp_d['cov90_change_pct']):.2f}%. "
        f"Indic NLP segmentation (lang='hi') extracts {lengths['total_sentences']:,} sentences (mean {sl['mean']:.2f} words, median {sl['median']:.1f}, "
        f"p95 {sl['p95']:.0f}), and code-point counting ({cp['mean']:.2f}) overstates visual akshara length ({ak['mean']:.2f}) by {ratio:.2f}x."
    )
    doc.add_page_break()

    # Chapters 1-6 concise mirror with tables and plots
    doc.add_heading("Chapter 1: Introduction", level=1)
    doc.add_paragraph(
        "Hindi (हिन्दी) is spoken by over 600 million people and written in the Devanagari abugida script. "
        "Combining multiple complementary corpora—Wikipedia (encyclopedic), Sangraha (curated web), IndicCorp v2 (news/web), "
        "and IITB En-Hi (formal/parallel)—mitigates single-domain bias while requiring rigorous noise auditing and dual cleaning."
    )

    doc.add_heading("Chapter 2: Solution Design", level=1)
    doc.add_paragraph(
        "The single-pass streaming architecture splits into two tracks after dual-output cleaning: word-level lexical/akshara "
        "analysis (hindi_clean_words.txt) and abbreviation-protected sentence segmentation (hindi_clean_for_sentences.txt)."
    )
    if (PLOTS_DIR / "fig0_architecture.png").exists():
        doc.add_picture(str(PLOTS_DIR / "fig0_architecture.png"), width=Inches(6.2))
    if (PLOTS_DIR / "fig0_akshara_diagram.png").exists():
        doc.add_picture(str(PLOTS_DIR / "fig0_akshara_diagram.png"), width=Inches(6.0))

    doc.add_heading("Chapter 3: Implementation Details", level=1)
    doc.add_paragraph(
        "Implemented in Python 3.12 (step1_ingest_corpora.py through step6_generate_plots.py) and Google Colab notebook "
        "Hindi_NLP_Phase1.ipynb using huggingface_hub, pyarrow, indic-nlp-library, regex (\\X), NumPy, SciPy, Matplotlib, and Seaborn."
    )

    doc.add_heading("Chapter 4: Results and Discussion", level=1)
    # Comparison table
    tbl = doc.add_table(rows=1, cols=4)
    tbl.style = "Table Grid"
    for j, h in enumerate(["Corpus Metric", "Raw Corpus", "Clean Corpus", "Change (%)"]):
        tbl.rows[0].cells[j].text = h
    for metric, r_val, c_val, chg in [
        ("Total Tokens (N)", f"{raw['total_tokens']:,}", f"{clean['total_tokens']:,}", f"{cmp_d['tokens_change_pct']:+.2f}%"),
        ("Total Unique Types (V)", f"{raw['total_types']:,}", f"{clean['total_types']:,}", f"{cmp_d['types_change_pct']:+.2f}%"),
        ("TTR (V/N)", f"{raw['ttr']:.6f}", f"{clean['ttr']:.6f}", f"{cmp_d['ttr_change_pct']:+.2f}%"),
        ("Hapax Legomena", f"{raw['hapax_count']:,}", f"{clean['hapax_count']:,}", f"{cmp_d['hapax_change_pct']:+.2f}%"),
        ("90% Coverage Types", f"{raw['coverage']['90']['types_needed']:,}", f"{clean['coverage']['90']['types_needed']:,}", f"{cmp_d['cov90_change_pct']:+.2f}%"),
        ("95% Coverage Types", f"{raw['coverage']['95']['types_needed']:,}", f"{clean['coverage']['95']['types_needed']:,}", f"{cmp_d['cov95_change_pct']:+.2f}%"),
    ]:
        row = tbl.add_row().cells
        row[0].text, row[1].text, row[2].text, row[3].text = metric, r_val, c_val, chg

    if (PLOTS_DIR / "fig5_corpus_comparison.png").exists():
        doc.add_picture(str(PLOTS_DIR / "fig5_corpus_comparison.png"), width=Inches(6.2))
    if (PLOTS_DIR / "hindi_nlp_phase1_plots.png").exists():
        doc.add_picture(str(PLOTS_DIR / "hindi_nlp_phase1_plots.png"), width=Inches(6.2))

    doc.add_heading("Chapter 5: Conclusion and Future Scope", level=1)
    doc.add_paragraph(
        f"Cleaning eliminated {abs(cmp_d['types_change_pct']):.2f}% of noisy types while losing only {abs(cmp_d['tokens_change_pct']):.2f}% of tokens. "
        f"Zipf's law (alpha={clean['zipf_alpha']:.2f}), 58.35% hapax rate, and {ratio:.2f}x code-point-to-akshara inflation motivate BPE/SentencePiece "
        f"and grapheme-aware modeling in Phase 2."
    )

    doc.add_heading("Chapter 6: References", level=1)
    for ref in [
        "[1] Zipf, G. K. (1949). Human Behavior and the Principle of Least Effort.",
        "[2] Khan, M. S. U. H., et al. (2024). IndicLLMSuite / Sangraha. ACL 2024.",
        "[3] Kakwani, D., et al. (2020). IndicNLPSuite & IndicCorp. Findings of EMNLP 2020.",
        "[4] Kunchukuttan, A., et al. (2018). The IIT Bombay English-Hindi Parallel Corpus. LREC 2018.",
        "[5] Kunchukuttan, A. The IndicNLP Library.",
        "[6] Unicode Consortium. Unicode Standard Annex #29: Unicode Text Segmentation.",
    ]:
        doc.add_paragraph(ref)

    doc.save(out_path)
    print(f"Saved editable DOCX report: {out_path}")


def main():
    manifest, val, noise, lex, lengths = load_all_metrics()
    html = build_html_report(manifest, val, noise, lex, lengths)
    html_path = Path("assets/_report_build.html")
    html_path.write_text(html, encoding="utf-8")

    pdf_out = Path("Hindi_NLP_Report.pdf")
    cmd = [
        EDGE_EXE,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        f"--user-data-dir={(ASSETS_DIR / '_edge_profile').resolve()}",
        f"--print-to-pdf={pdf_out.resolve()}",
        "--no-pdf-header-footer",
        html_path.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Saved PDF report: {pdf_out}")

    build_docx_report(manifest, val, noise, lex, lengths, Path("Hindi_NLP_Report.docx"))


if __name__ == "__main__":
    main()
