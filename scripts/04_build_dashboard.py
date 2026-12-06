"""Step 4: put data.json into the dashboard template -> docs/index.html (GitHub Pages)"""
import json
from pathlib import Path
data = json.loads(Path("data/processed/data.json").read_text(encoding="utf-8"))
html = Path("dashboard/template.html").read_text(encoding="utf-8")
html = html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
Path("docs/index.html").write_text(html, encoding="utf-8")
print("docs/index.html written,", len(html) // 1024, "KB")
