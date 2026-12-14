"""Render release text and a badge from the same published manifest."""

from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
m = json.loads((root / "api/v4/index.json").read_text())
a = m["atlas"]
s = a["statuses"]
c = m["changes"]
text = f"""## OUI Atlas · {m['date']}

[Search the registry](https://dagnazty.dev/oui/) · [Organizations](https://dagnazty.dev/oui/#directory) · [Compare snapshots](https://dagnazty.dev/oui/#changes)

| Registry | Records |
| --- | ---: |
| Current IEEE entries, including company IDs | {s['current']:,} |
| Deregistered | {s['deregistered']:,} |
| Legacy | {s['legacy']:,} |
| **Total** | **{m['total']:,}** |

The comparison with {m['archive'][0]['date']} includes {c['added']:,} additions, {c['changed']:,} changes and {c['removed']:,} removals across the current and legacy catalogs. The historical archive is counted separately.

{a['classified']:,} entries include organization-level product context. {a['confidence']['unknown']:,} remain unclassified.

### Using this release

The ZIP includes CSV, compact JSON, the organization directory, the historical list and reports. The complete export set is linked from the tagged repository. Verify downloads using SHA256SUMS.

Version 4 adds historical rows to the structured exports. Filter by the status field when you need only current assignments. Plain text and the existing first-byte and v3 catalogs exclude deregistered rows. The new organization field groups alternate spellings. The original manufacturer field retains the registered name.

Thanks to [Ringmast4r](https://github.com/Ringmast4r/OUI-Master-Database) for the original project and organization map.
"""
(root / "RELEASE.md").write_text(text)
(root / "docs").mkdir(exist_ok=True)
badge = f"""<svg xmlns="http://www.w3.org/2000/svg" width="292" height="26" role="img" aria-label="{m['total']:,} records, refreshed {m['date']}"><rect width="292" height="26" fill="#232326" rx="5"/><path fill="#ff503c" d="M5 0H138V26H5Q0 26 0 21V5Q0 0 5 0"/><g font-family="Verdana,sans-serif" font-size="12" text-anchor="middle"><text x="69" y="17.5" fill="#090909" font-weight="bold">{m['total']:,} records</text><text x="215" y="17.5" fill="#fff">Updated {m['date']}</text></g></svg>"""
(root / "docs" / "snapshot.svg").write_text(badge + "\n")
