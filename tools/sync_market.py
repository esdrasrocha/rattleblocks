"""Refresh the embedded catalog and recorded cases so the page works offline."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
page = root / "docs/index.html"
html = page.read_text()
result = html
for key, source in (("manifest", "python/brdocs/catalog.json"), ("samples", "docs/join-demo.json")):
    start = f'<script type="application/json" id="{key}">'
    before, rest = result.split(start)
    _, after = rest.split("</script>", 1)
    data = json.dumps(json.loads((root / source).read_bytes()), ensure_ascii=False)
    result = before + start + data.replace("<", "\\u003c") + "</script>" + after
if "--check" in sys.argv:
    if result != html:
        raise SystemExit("Run python3 tools/sync_market.py")
else:
    page.write_text(result)
