# Statistical Analysis and Preprocessing of a Multi-Corpus Hindi Dataset

End-to-end Phase-1 NLP corpus engineering pipeline in **Hindi (Devanagari)** unifying four complementary domains (**50,000 documents**, **147.38 MB**, **11.65M raw tokens**):

1. **Hindi Wikipedia** (10,000 encyclopedic articles)
2. **AI4Bharat Sangraha (`verified/hin`)** (10,000 curated web documents)
3. **AI4Bharat IndicCorp v2 (`hi-1`)** (25,000 news & web crawl paragraphs)
4. **CFILT IITB English–Hindi (`hi` side)** (5,000 grouped formal/parallel documents; 50,000 sentences)

---

## Key Empirical Results

| Metric | Raw Corpus | Clean Corpus | Change |
| :--- | ---: | ---: | ---: |
| Total Tokens ($N$) | 11,654,757 | 10,910,619 | -6.38% |
| Unique Word Types ($V$) | 605,301 | 308,521 | -49.03% |
| Type-Token Ratio (TTR) | 0.051936 | 0.028277 | -45.55% |
| Hapax Legomena ($f = 1$) | 400,742 (66.21%) | 180,024 (58.35%) | -55.08% |
| Types for 90% Coverage | 30,366 | 11,856 | -60.96% |
| Types for 95% Coverage | 119,412 | 33,086 | -72.29% |

- **Sentence Segmentation (`indic-nlp-library`, `lang="hi"` with 23 protected abbreviations):** 580,920 clean sentences (mean `18.77` words, median `16.0`, mode `11`, 95th percentile `40`).
- **Script-Aware Word Length (`len()` vs. `regex \X`):** Mean `7.35` Unicode code points vs. `3.85` visual *aksharas* (`1.91×` inflation under naive `len()`).
- **Zipf's Law:** Power-law decay with fitted exponent $\alpha \approx 1.47$.

---

## Project Structure

- `step1_ingest_corpora.py` — Multi-corpus acquisition & merge (`hindi_raw.txt`)
- `step2_validate_encoding.py` — Strict UTF-8, BOM, and LF normalization (`hindi_utf8.txt`)
- `step3_noise_audit_and_clean.py` — 4-category raw noise audit + dual-output cleaning (`hindi_clean_words.txt`, `hindi_clean_for_sentences.txt`)
- `step4_lexical_and_zipf_analysis.py` — Pass 1 vs. Pass 2 lexical profiling, Zipf slope, coverage curves, and per-source metrics
- `step5_segment_and_lengths.py` — Abbreviation-protected Indic NLP sentence segmentation & code-point vs. *akshara* lengths
- `step6_generate_plots.py` — Generates diagnostic plots under `plots/`
- `step7_lexical_nlp_pipeline.py` — Indic Unicode normalization, stop-word removal, Snowball Hindi stemming, and bigram collocations (`hindi_nlp_ready.txt`)
- `build_diagrams.py`, `build_notebook.py`, `build_report.py`, `build_docx_report.py`, `build_ppt.py` — Deliverable builders
- `Hindi_NLP_Phase1.ipynb` — Google Colab notebook
- `Hindi_NLP_Report.pdf` & `Hindi_NLP_Report.docx` — Full project report
- `Hindi_NLP_Phase1_Review.pptx` — 18-slide presentation deck
- `results/` — JSON summaries (`ingestion_manifest.json`, `validation_stats.json`, `noise_audit.json`, `lexical_stats.json`, `length_stats.json`, `analysis_summary.txt`)
- `samples/` — Real excerpts from all 4 raw corpora and the final cleaned/segmented outputs (`hindi_clean_words.txt`, `hindi_sentences.txt`)
- `plots/` — High-DPI diagnostic charts & diagrams

---

## Quick Start

```powershell
python -m venv .venv_hindi
.\.venv_hindi\Scripts\Activate.ps1
pip install -r requirements.txt

# Note: step1_ingest_corpora.py expects local Hindi Wikipedia at hindi-wiki/data/hiwiki_01_of_01.txt.gz
# and streams Sangraha, IndicCorp v2, and IITB En-Hi from HuggingFace.
python -u step1_ingest_corpora.py
python step2_validate_encoding.py
python step3_noise_audit_and_clean.py
python step4_lexical_and_zipf_analysis.py
python step5_segment_and_lengths.py
python step6_generate_plots.py
```
