"""Create clean institutional emblem asset and render Devanagari-safe diagrams via Edge headless."""

import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = Path("assets")
PLOTS_DIR = Path("plots")
RESULTS_DIR = Path("results")
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def make_crest(out_path: Path):
    size = 240
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    # Outer double ring in deep navy
    navy = (22, 46, 92, 255)
    maroon = (153, 27, 27, 255)
    d.ellipse([8, 8, size - 8, size - 8], outline=navy, width=6)
    d.ellipse([24, 24, size - 24, size - 24], outline=navy, width=3)
    # Inner shield/crest
    d.polygon([(70, 68), (170, 68), (170, 132), (120, 178), (70, 132)], outline=maroon, fill=(248, 250, 252, 255), width=5)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 54)
        sub = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
        sub = ImageFont.load_default()
    d.text((120, 114), "RV", fill=navy, font=font, anchor="mm")
    d.text((120, 198), "RVCE", fill=maroon, font=sub, anchor="mm")
    img.save(out_path)


def render_html_png(html: str, out_png: Path, width: int, height: int):
    tmp_html = ASSETS_DIR / f"_tmp_{out_png.stem}.html"
    tmp_png = ASSETS_DIR / f"_tmp_{out_png.stem}.png"
    tmp_html.write_text(html, encoding="utf-8")
    cmd = [
        EDGE_EXE,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        f"--user-data-dir={ (ASSETS_DIR / '_edge_profile').resolve() }",
        f"--window-size={width},{height}",
        f"--screenshot={tmp_png.resolve()}",
        tmp_html.resolve().as_uri(),
    ]
    subprocess.run(cmd, check=True, timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = Image.open(tmp_png)
    im.save(out_png)
    tmp_html.unlink(missing_ok=True)
    tmp_png.unlink(missing_ok=True)


def build_diagrams():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    make_crest(ASSETS_DIR / "rvce_crest.png")

    lex = json.loads((RESULTS_DIR / "lexical_stats.json").read_text(encoding="utf-8"))
    len_s = json.loads((RESULTS_DIR / "length_stats.json").read_text(encoding="utf-8"))

    raw_n = lex["raw"]["total_tokens"] / 1e6
    raw_v = lex["raw"]["total_types"] / 1e3
    cln_n = lex["clean"]["total_tokens"] / 1e6
    cln_v = lex["clean"]["total_types"] / 1e3
    sents_k = len_s["total_sentences"] / 1e3
    s_mean = len_s["sentence_length_words"]["mean"]
    s_med = len_s["sentence_length_words"]["median"]
    s_p95 = int(len_s["sentence_length_words"]["p95"])
    cp_mean = len_s["word_length_codepoints"]["mean"]
    ak_mean = len_s["word_length_aksharas"]["mean"]

    arch_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:18px; background:#fff; font-family:'Segoe UI', 'Nirmala UI', sans-serif; }}
.box-wrap {{ border:2px solid #cbd5e1; border-radius:10px; padding:16px; background:#f8fafc; }}
.row {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
.stage {{ flex:1; border:2px solid #1e3a8a; border-radius:8px; background:#fff; overflow:hidden; box-shadow:0 1px 3px rgba(0,0,0,0.08); }}
.stage.red {{ border-color:#991b1b; }}
.sh {{ background:#1e3a8a; color:#fff; font-weight:700; font-size:13px; padding:6px 8px; text-align:center; }}
.stage.red .sh {{ background:#991b1b; }}
.sb {{ padding:8px; font-size:12px; color:#1e293b; text-align:center; line-height:1.45; }}
.arrow {{ font-size:20px; font-weight:900; color:#334155; }}
.tracks {{ display:flex; gap:18px; margin-top:16px; }}
.track {{ flex:1; border:2px solid #1e3a8a; border-radius:8px; background:#fff; padding:10px 12px; }}
.th {{ font-weight:700; font-size:13.5px; color:#1e3a8a; border-bottom:1.5px solid #cbd5e1; padding-bottom:5px; margin-bottom:9px; text-align:center; }}
.subrow {{ display:flex; gap:8px; }}
.sub {{ flex:1; border:1.5px solid #64748b; border-radius:6px; padding:7px; background:#f8fafc; font-size:11.5px; text-align:center; line-height:1.4; }}
.sub b {{ display:block; color:#0f172a; margin-bottom:2px; font-size:12px; }}
</style></head><body>
<div class="box-wrap">
  <div class="row">
    <div class="stage"><div class="sh">1. Multi-Corpus Ingest</div><div class="sb">Wiki + Sangraha + IndicCorp + IITB<br>50k docs (147.4 MB)</div></div>
    <div class="arrow">→</div>
    <div class="stage"><div class="sh">2. Encoding Check</div><div class="sb">Strict UTF-8, BOM/CRLF<br>178,256 lines, LF norm</div></div>
    <div class="arrow">→</div>
    <div class="stage"><div class="sh">3. Raw Profile</div><div class="sb">N={raw_n:.2f}M, V={raw_v:.1f}k<br>Noise Audit (4 types)</div></div>
    <div class="arrow">→</div>
    <div class="stage red"><div class="sh">4. Dual Cleaning</div><div class="sb">Strip URLs/Latin/Digits<br>Keep U+0900–097F + ZWJ</div></div>
    <div class="arrow">→</div>
    <div class="stage"><div class="sh">5. Dual Outputs</div><div class="sb">clean_words.txt<br>clean_for_sentences.txt</div></div>
  </div>
  <div class="tracks">
    <div class="track">
      <div class="th">Word-Level Statistical &amp; Script Analysis</div>
      <div class="subrow">
        <div class="sub"><b>Clean Profile</b>N={cln_n:.2f}M, V={cln_v:.1f}k<br>TTR, Hapax (f=1)</div>
        <div class="sub"><b>Zipf &amp; Coverage</b>Log-Log (α={lex['clean']['zipf_alpha']:.2f})<br>10%–99% thresholds</div>
        <div class="sub"><b>Akshara Length</b>len() vs regex \\X<br>{cp_mean:.2f} vs {ak_mean:.2f} mean</div>
      </div>
    </div>
    <div class="track">
      <div class="th">Sentence Segmentation &amp; Length Analysis</div>
      <div class="subrow">
        <div class="sub"><b>Indic NLP Split</b>Protect abbrevs (डॉ., रु.)<br>Restore &amp; filter ≥ 2 words</div>
        <div class="sub"><b>{sents_k:.1f}k Sentences</b>Mean {s_mean:.2f}, Med {s_med:.1f}<br>95th %ile = {s_p95} words</div>
      </div>
    </div>
  </div>
</div>
</body></html>"""

    akshara_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
body {{ margin:0; padding:16px 20px; background:#fff; font-family:'Segoe UI', 'Nirmala UI', sans-serif; }}
.title {{ text-align:center; font-weight:700; font-size:16px; color:#0f172a; margin-bottom:14px; }}
.row {{ display:flex; align-items:center; justify-content:center; gap:14px; }}
.grp {{ display:flex; gap:7px; align-items:flex-end; }}
.card {{ width:64px; border-radius:7px; padding:8px 4px; text-align:center; color:#fff; font-weight:700; }}
.cp {{ background:#1e3a8a; border:2px solid #1e40af; }}
.cp.virama {{ background:#475569; border-color:#334155; }}
.ak {{ background:#991b1b; border:2px solid #7f1d1d; width:96px; }}
.glyph {{ font-size:24px; line-height:1.3; font-family:'Nirmala UI', 'Noto Sans Devanagari', sans-serif; }}
.cap {{ font-size:10.5px; font-weight:500; opacity:0.95; margin-top:4px; }}
.lbl {{ text-align:center; font-size:12.5px; font-weight:700; margin-bottom:6px; }}
.lbl.blue {{ color:#1e3a8a; }}
.lbl.red {{ color:#991b1b; }}
.arrow {{ font-size:28px; color:#991b1b; font-weight:900; padding:0 6px; }}
.foot {{ text-align:center; margin-top:14px; font-size:12.5px; color:#334155; font-style:italic; }}
</style></head><body>
<div class="title">Word: हिन्दी (&quot;Hindi&quot;)</div>
<div class="row">
  <div>
    <div class="lbl blue">Python len(word) = 6 Unicode Code Points</div>
    <div class="grp">
      <div class="card cp"><div class="glyph">ह</div><div class="cap">U+0939</div></div>
      <div class="card cp"><div class="glyph">ि</div><div class="cap">U+093F</div></div>
      <div class="card cp"><div class="glyph">न</div><div class="cap">U+0928</div></div>
      <div class="card cp virama"><div class="glyph">◌्</div><div class="cap">Virama</div></div>
      <div class="card cp"><div class="glyph">द</div><div class="cap">U+0926</div></div>
      <div class="card cp"><div class="glyph">ी</div><div class="cap">U+0940</div></div>
    </div>
  </div>
  <div class="arrow">→</div>
  <div>
    <div class="lbl red">regex.findall(r&quot;\\X&quot;, word) = 2 Grapheme Clusters</div>
    <div class="grp">
      <div class="card ak"><div class="glyph">हि</div><div class="cap">Akshara 1 (ह+ि)</div></div>
      <div class="card ak"><div class="glyph">न्दी</div><div class="cap">Akshara 2 (न्+द+ी)</div></div>
    </div>
  </div>
</div>
<div class="foot">Across all {lex['clean']['total_types']:,} clean unique types: mean {cp_mean:.2f} code points vs. {ak_mean:.2f} grapheme clusters ({len_s['codepoint_to_akshara_ratio']:.2f}× inflation under naive len()).</div>
</body></html>"""

    render_html_png(arch_html, PLOTS_DIR / "fig0_architecture.png", 1060, 320)
    render_html_png(akshara_html, PLOTS_DIR / "fig0_akshara_diagram.png", 960, 235)
    print("Generated crest and Devanagari-safe architecture/akshara diagrams.")


if __name__ == "__main__":
    build_diagrams()
