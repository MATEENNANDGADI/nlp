"""Multi-corpus Hindi ingestion pipeline.

Combines four complementary Hindi domains into a unified raw corpus (`hindi_raw.txt`)
and saves per-source raw files under `corpus_sources/` for cross-domain profiling:
1. Local Plaintext Hindi Wikipedia (Encyclopedic)
2. AI4Bharat IndicCorp v2 hi-1.txt (News, Blogs & Crawled Web)
3. CFILT IITB English-Hindi hi side (Formal, Judiciary, Literature, Parallel)
4. AI4Bharat Sangraha verified/hin (Verified Curated Web)
"""

import gzip
import json
import os
from pathlib import Path
import pyarrow.parquet as pq
import requests

os.environ["HF_HUB_DISABLE_XET"] = "1"

OUT_DIR = Path("corpus_sources")
CACHE_DIR = OUT_DIR / ".parquet_cache"
RAW_OUT = Path("hindi_raw.txt")
MANIFEST_OUT = Path("results/ingestion_manifest.json")

WIKI_GZ = Path("hindi-wiki/data/hiwiki_01_of_01.txt.gz")

TARGETS = {
    "wikipedia": 10000,
    "indiccorp": 25000,
    "iitb_en_hi": 5000,  # each document groups 10 parallel sentences -> 50,000 sentences
    "sangraha": 10000,
}


def download_parquet_cached(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 10_000_000:
        print(f"    Using cached {dest.name} ({dest.stat().st_size / (1024*1024):.1f} MB)", flush=True)
        return dest

    tmp = dest.with_suffix(".part")
    print(f"    Downloading {dest.name}...", flush=True)
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        next_log = 30 * 1024 * 1024
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                f.write(chunk)
                got += len(chunk)
                if got >= next_log:
                    pct = f" ({got / total * 100:.1f}%)" if total else ""
                    print(f"      {got / (1024*1024):.1f} MB{pct}", flush=True)
                    next_log += 30 * 1024 * 1024
    tmp.replace(dest)
    print(f"    Saved {dest.name} ({dest.stat().st_size / (1024*1024):.1f} MB)", flush=True)
    return dest


def ingest_wikipedia(limit: int, out_path: Path) -> dict:
    if not WIKI_GZ.exists():
        raise FileNotFoundError(f"Missing local Wikipedia archive: {WIKI_GZ}")

    docs = 0
    chars = 0
    with gzip.open(WIKI_GZ, "rt", encoding="utf-8", errors="replace") as gz, open(
        out_path, "w", encoding="utf-8", newline="\n"
    ) as out:
        while docs < limit:
            title = gz.readline()
            if not title:
                break
            body = gz.readline()
            _ = gz.readline()
            title_s = title.strip()
            body_s = body.strip()
            if len(body_s) < 50:
                continue
            doc_text = f"{title_s}\n{body_s}"
            out.write(doc_text + "\n\n")
            docs += 1
            chars += len(doc_text)
    return {"source": "Hindi Wikipedia (Local)", "domain": "Encyclopedic", "docs": docs, "chars": chars}


def ingest_indiccorp(limit: int, out_path: Path) -> dict:
    url = "https://huggingface.co/datasets/ai4bharat/IndicCorpV2/resolve/main/data/hi-1.txt"
    docs = 0
    chars = 0
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        r.encoding = "utf-8"
        with open(out_path, "w", encoding="utf-8", newline="\n") as out:
            for line in r.iter_lines(decode_unicode=True):
                if not line:
                    continue
                text = line.strip()
                if len(text) < 40:
                    continue
                out.write(text + "\n\n")
                docs += 1
                chars += len(text)
                if docs >= limit:
                    break
    return {"source": "AI4Bharat IndicCorp v2 (hi-1)", "domain": "News & Web Crawl", "docs": docs, "chars": chars}


def ingest_iitb(limit_docs: int, out_path: Path, group_size: int = 10) -> dict:
    pq_path = download_parquet_cached(
        "https://huggingface.co/datasets/cfilt/iitb-english-hindi/resolve/main/data/train-00000-of-00001.parquet",
        CACHE_DIR / "iitb_train.parquet",
    )
    pf = pq.ParquetFile(pq_path)
    docs = 0
    chars = 0
    buf = []
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        for batch in pf.iter_batches(batch_size=2048, columns=["translation"]):
            for tr in batch.column("translation").to_pylist():
                hi = ((tr or {}).get("hi") or "").strip()
                if len(hi) < 15:
                    continue
                buf.append(hi)
                if len(buf) >= group_size:
                    doc_text = " ".join(buf)
                    out.write(doc_text + "\n\n")
                    docs += 1
                    chars += len(doc_text)
                    buf.clear()
                    if docs >= limit_docs:
                        break
            if docs >= limit_docs:
                break
    return {"source": "CFILT IITB En-Hi (hi side)", "domain": "Formal / Parallel", "docs": docs, "chars": chars}


def ingest_sangraha(limit: int, out_path: Path) -> dict:
    pq_path = download_parquet_cached(
        "https://huggingface.co/datasets/ai4bharat/sangraha/resolve/main/verified/hin/data-0.parquet",
        CACHE_DIR / "sangraha_verified_hin_0.parquet",
    )
    pf = pq.ParquetFile(pq_path)
    docs = 0
    chars = 0
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        for batch in pf.iter_batches(batch_size=1024, columns=["text"]):
            for val in batch.column("text").to_pylist():
                text = (val or "").strip()
                if len(text) < 50:
                    continue
                out.write(text + "\n\n")
                docs += 1
                chars += len(text)
                if docs >= limit:
                    break
            if docs >= limit:
                break
    return {"source": "AI4Bharat Sangraha (verified/hin)", "domain": "Curated Web", "docs": docs, "chars": chars}


def merge_sources(source_files: list[Path], out_path: Path) -> int:
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        for src in source_files:
            with open(src, "r", encoding="utf-8") as f:
                for line in f:
                    out.write(line)
    return out_path.stat().st_size


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)

    wiki_file = OUT_DIR / "wikipedia_raw.txt"
    indiccorp_file = OUT_DIR / "indiccorp_raw.txt"
    iitb_file = OUT_DIR / "iitb_raw.txt"
    sangraha_file = OUT_DIR / "sangraha_raw.txt"

    print("[1/4] Ingesting Hindi Wikipedia (local)...", flush=True)
    stats = {"wikipedia": ingest_wikipedia(TARGETS["wikipedia"], wiki_file)}
    print("  ->", stats["wikipedia"], flush=True)

    print("[2/4] Streaming AI4Bharat IndicCorp v2 (hi-1)...", flush=True)
    stats["indiccorp"] = ingest_indiccorp(TARGETS["indiccorp"], indiccorp_file)
    print("  ->", stats["indiccorp"], flush=True)

    print("[3/4] Downloading & reading CFILT IITB En-Hi (hi side)...", flush=True)
    stats["iitb_en_hi"] = ingest_iitb(TARGETS["iitb_en_hi"], iitb_file)
    print("  ->", stats["iitb_en_hi"], flush=True)

    print("[4/4] Downloading & reading AI4Bharat Sangraha (verified/hin)...", flush=True)
    stats["sangraha"] = ingest_sangraha(TARGETS["sangraha"], sangraha_file)
    print("  ->", stats["sangraha"], flush=True)

    source_files = [wiki_file, sangraha_file, indiccorp_file, iitb_file]
    total_bytes = merge_sources(source_files, RAW_OUT)
    total_docs = sum(v["docs"] for v in stats.values())

    manifest = {
        "total_docs": total_docs,
        "raw_file": str(RAW_OUT),
        "raw_bytes": total_bytes,
        "raw_mb": round(total_bytes / (1024 * 1024), 2),
        "sources": stats,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nMerged {total_docs:,} documents into {RAW_OUT} ({manifest['raw_mb']} MB)", flush=True)


if __name__ == "__main__":
    main()
