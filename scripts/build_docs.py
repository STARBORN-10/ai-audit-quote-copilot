"""Turn the Markdown reports into PDF. Usage: python scripts/build_docs.py"""
import subprocess, sys, tempfile
from pathlib import Path
from markdown_it import MarkdownIt
ROOT = Path(__file__).resolve().parent.parent
STYLE = """@page{size:A4;margin:15mm 17mm 16mm}body{font:9.8pt/1.42 Hind,'Segoe UI','Noto Sans',sans-serif;color:#17302f;margin:0}h1{font-size:21pt;line-height:1.2;margin:0 0 4pt}h1+p{color:#4c6664;margin-bottom:14pt}
h2{font-size:13pt;margin:17pt 0 5pt;color:#0b5d5e;break-after:avoid}p{margin:0 0 7pt}ul,ol{margin:0 0 8pt;padding-left:16pt}li{margin:2.5pt 0}table{width:100%;border-collapse:collapse;margin:5pt 0 11pt;font-size:9pt;line-height:1.34;break-inside:avoid}
th{text-align:left;border-bottom:1pt solid #17302f;padding:4pt 8pt 4pt 0;vertical-align:bottom}td{border-bottom:.5pt solid #cddcda;padding:4.5pt 8pt 4.5pt 0;vertical-align:top}tr{break-inside:avoid}code{font:8.8pt Consolas,monospace;background:#eff5f4;padding:1pt 3pt}
.flow{display:grid;grid-template-columns:repeat(6,1fr);gap:5pt;margin:7pt 0 10pt}.flow div{background:#eff5f4;padding:6pt 7pt;font-size:8.3pt;line-height:1.35}.flow b{display:block;color:#0b5d5e;font-size:9.3pt;margin-bottom:2pt}"""
md = MarkdownIt("commonmark", {"html": True}).enable("table")
for source in sorted((ROOT / "docs").glob("*.md")):
    text = source.read_text(encoding="utf-8")
    page = f"<!doctype html><html lang=en><meta charset=utf-8><title>{text.splitlines()[0].lstrip('# ')}</title><style>{STYLE}</style><body>{md.render(text)}</body></html>"
    with tempfile.TemporaryDirectory() as folder:
        html = Path(folder) / "d.html"; html.write_text(page, encoding="utf-8")
        subprocess.run([sys.executable, "-m", "copilot.document", str(html), str(source.with_suffix(".pdf"))], cwd=ROOT, check=True)
    print("built", source.with_suffix(".pdf").name)
