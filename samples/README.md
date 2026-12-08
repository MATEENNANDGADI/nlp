# Sample Corpora & Final Output Excerpts

Because GitHub enforces a 100 MB per-file limit, the full multi-corpus text files (`140–163 MB` each) are stored locally and regenerated via `step1_ingest_corpora.py`–`step5_segment_and_lengths.py`. This folder provides authentic excerpts from each source corpus and the final cleaned outputs:

| File | Stage | Source / Description |
| :--- | :--- | :--- |
| `1_wikipedia_raw_sample.txt` | Raw Input 1 | Excerpt from `corpus_sources/wikipedia_raw.txt` (10,000 Hindi Wikipedia articles; shows Wiki markup `==`, `*`, English titles) |
| `2_sangraha_raw_sample.txt` | Raw Input 2 | Excerpt from `corpus_sources/sangraha_raw.txt` (10,000 `ai4bharat/sangraha` `verified/hin` documents) |
| `3_indiccorp_raw_sample.txt` | Raw Input 3 | Excerpt from `corpus_sources/indiccorp_raw.txt` (25,000 `ai4bharat/IndicCorpV2` `hi-1` news/web paragraphs) |
| `4_iitb_raw_sample.txt` | Raw Input 4 | Excerpt from `corpus_sources/iitb_raw.txt` (5,000 grouped `cfilt/iitb-english-hindi` parallel/UI documents) |
| `5_hindi_clean_words_sample.txt` | Final Clean Words | Excerpt from `hindi_clean_words.txt` (Devanagari letters + ZWJ/ZWNJ only; stripped of punctuation, Latin, digits, URLs) |
| `6_hindi_sentences_sample.txt` | Sentence Segmented | First 50 segmented sentences from `hindi_sentences.txt` (`580,920` total sentences, one per line) |
| `7_hindi_nlp_ready_sample.txt` | Lexical NLP-Ready | First 50 Indic-normalized, stop-word-filtered, Snowball-stemmed sentences from `hindi_nlp_ready.txt` (`574,850` sentences) |
