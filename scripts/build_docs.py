"""Turn the Markdown reports into PDF. Usage: python scripts/build_docs.py"""
import base64, re, subprocess, sys, tempfile
from pathlib import Path
from markdown_it import MarkdownIt
ROOT = Path(__file__).resolve().parent.parent
STYLE = """@page{size:A4;margin:13mm 16mm 13mm}body{font:9.7pt/1.4 Hind,'Segoe UI','Noto Sans',sans-serif;color:#17302f;margin:0}h1{font-size:21pt;line-height:1.2;margin:0 0 4pt}h1+p{color:#4c6664;margin-bottom:14pt}
h2{font-size:13pt;margin:14pt 0 4pt;color:#0b5d5e;break-after:avoid}p{margin:0 0 7pt}ul,ol{margin:0 0 8pt;padding-left:16pt}li{margin:2.5pt 0}table{width:100%;border-collapse:collapse;margin:5pt 0 11pt;font-size:9pt;line-height:1.34;break-inside:avoid}
th{text-align:left;border-bottom:1pt solid #17302f;padding:4pt 8pt 4pt 0;vertical-align:bottom}td{border-bottom:.5pt solid #cddcda;padding:4.5pt 8pt 4.5pt 0;vertical-align:top}tr{break-inside:avoid}code{font:8.8pt Consolas,monospace;background:#eff5f4;padding:1pt 3pt}
.flow{display:grid;grid-template-columns:repeat(6,1fr);gap:5pt;margin:7pt 0 10pt}.flow div{background:#eff5f4;padding:6pt 7pt;font-size:8.3pt;line-height:1.35}.flow b{display:block;color:#0b5d5e;font-size:9.3pt;margin-bottom:2pt}"""
# The project report also has a cover, pictures, a chart and page numbers.
REPORT = """@page{margin:15mm 17mm 16mm;@bottom-left{content:"AI Audit & Quote Copilot, project report";font:8pt Hind,'Segoe UI',sans-serif;color:#4c6664}@bottom-right{content:counter(page);font:8pt Hind,'Segoe UI',sans-serif;color:#4c6664}}@page cover{margin:0;@bottom-left{content:""}@bottom-right{content:""}}
body{font-size:10.2pt;line-height:1.48;-webkit-print-color-adjust:exact}h2{font-size:17pt;line-height:1.25;margin:20pt 0 6pt}h3{font-size:11.5pt;margin:12pt 0 3pt;break-after:avoid}
.cover{page:cover;break-after:page;box-sizing:border-box;height:296.8mm;padding:24mm 20mm 18mm;background:#041f20;color:#fff;display:flex;flex-direction:column}.cover h1{max-width:130mm;text-wrap:balance;font-size:41pt;line-height:1.05;margin:0 0 10pt;color:#fff}.cover p{color:#d9e9e6;font-size:13pt;margin:0 0 6pt;max-width:145mm}.cover img{width:100%;border-radius:8pt;margin:12mm 0 0;border:0}.cover .by{margin-top:auto;display:grid;grid-template-columns:1fr 1.35fr;gap:10mm;font-size:10.5pt;line-height:1.55}.cover .by b{color:#ffd866}.cover a{color:#fff}
img{display:block;box-sizing:border-box;width:100%;border:.6pt solid #cddcda;border-radius:5pt;margin:6pt 0 4pt}img[alt^="Request goes"]{border:0}figure{margin:7pt 0 11pt;break-inside:avoid}.show{display:grid;grid-template-columns:1fr 1.75fr;gap:7mm;break-inside:avoid;margin:0 0 5mm}.show h3{margin-top:4pt}.show figure{margin:0}table{break-inside:auto}p:has(+pre){break-after:avoid}figcaption{font-size:8.8pt;color:#4c6664}a{color:#0b5d5e}pre{background:#eff5f4;padding:8pt 10pt;border-radius:4pt;break-inside:avoid}pre code{background:none;padding:0}
.bars{margin:6pt 0 10pt;break-inside:avoid}.bars div{display:grid;grid-template-columns:58mm 1fr 15mm;gap:4mm;align-items:center;margin:3pt 0;font-size:9.4pt}.bars i{display:block;height:11pt;background:#a9c6c1;border-radius:0 3pt 3pt 0}.bars b{text-align:right}.bars .win i{background:#0b5d5e}.bars .win span{font-weight:700}"""
def picture(m, folder):
    file = folder / m[1]
    kind = "svg+xml" if file.suffix == ".svg" else file.suffix[1:]
    return f'src="data:image/{kind};base64,{base64.b64encode(file.read_bytes()).decode()}"'
md = MarkdownIt("commonmark", {"html": True}).enable("table")
for source in sorted((ROOT / "docs").glob("*.md")):
    text = source.read_text(encoding="utf-8")
    page = f"<!doctype html><html lang=en><meta charset=utf-8><title>{re.search(r'(?:# |<h1>)([^<\n]+)', text)[1]}</title><style>{STYLE}{REPORT if source.stem == 'project-report' else ''}</style><body>{md.render(text)}</body></html>"
    page = re.sub(r'src="(images/[^"]+)"', lambda m: picture(m, source.parent), page)
    with tempfile.TemporaryDirectory() as folder:
        html = Path(folder) / "d.html"; html.write_text(page, encoding="utf-8")
        subprocess.run([sys.executable, "-m", "copilot.document", str(html), str(source.with_suffix(".pdf"))], cwd=ROOT, check=True)
    print("built", source.with_suffix(".pdf").name)
