"""Refresh the embedded catalog so the marketplace also works offline."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
catalog = json.loads((root / 'python/brdocs/catalog.json').read_text())
page = root / "docs/index.html"
html = page.read_text()
start = '<script type="application/json" id="manifest">'
before, rest = html.split(start)
_, after = rest.split('</script>', 1)
result = before + start + json.dumps(catalog, ensure_ascii=False).replace("<", "\\u003c") + '</script>' + after
if "--check" in sys.argv:
    if result != html:
        raise SystemExit("Run python3 tools/sync_market.py")
else:
    page.write_text(result)
