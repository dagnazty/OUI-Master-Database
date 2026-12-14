# OUI Master Database

[Open the registry](https://dagnazty.dev/oui/) · [Compare releases](https://dagnazty.dev/oui/#changes) · [Download files](https://dagnazty.dev/oui/#downloads) · [Quality report](https://dagnazty.dev/oui/#insights) · [Latest counts](LISTS/stats.txt)

[![Refresh status](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/update-database.yml/badge.svg)](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/update-database.yml)

[![OUI Master Database](https://dagnazty.dev/oui/preview.png)](https://dagnazty.dev/oui/)

Search public IEEE assignments by prefix or organization, inspect registration histories, compare snapshots or save a copy for offline use. The web app processes your query locally. A shared record link contains its public prefix. No device-specific suffix is needed.

## What counts as a record

Every distinct prefix **and its length** counts once. A single organization can hold many registrations. The primary name comes from IEEE. Alternate names, historical names and short names stay searchable. Two historical IEEE prefixes have conflicting assignments in the initial v3 release. The [quality report](LISTS/quality.json) lists all such names.

| Registry | Assigned bits | EUI-48 block size |
| --- | ---: | ---: |
| MA-L | 24 | 16,777,216 |
| MA-M | 28 | 1,048,576 |
| MA-S and legacy IAB | 36 | 4,096 |
| CID | 24 | Company identifier only |
| Community | Varies | Separate reference records |

The organization holding a block need not be the brand of a finished product. Country is a best-effort reading of the registered address. Historical dates are first observations in Mac-Tracker. Device type is left empty because a company name alone cannot establish the product type.

## Version 3.2

The [December 2025 release](https://github.com/dagnazty/OUI-Master-Database/tree/51e4e4764243c298287cf1b451dec9ca125909ec/LISTS) had 86,106 rows. Normalizing the original sources produced 56,439 distinct prefixes. The first v3 snapshot on December 14, 2026 contains 59,561. It added 3,122 and changed 440 names, registries or countries, with no removals. See the [latest comparison](LISTS/changes.json) for subsequent releases.

The web app retains five themes, shows source conflicts and provides a searchable historical view. Use **Downloads → Save site offline** before disconnecting. Repeat after an update to replace the local snapshot.

## Files

Original filenames remain available. Version 3 changes row counts, normalizes keys and aligns the full export schemas. Consumers that use fixed column positions or nonstandard aliases should migrate by field name or pin the prior snapshot.

| File | Contents |
| --- | --- |
| [CSV](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.csv) · [TSV](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.tsv) | Full, quoted UTF-8 data. Import prefix fields as text. |
| [TXT](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.txt) | Six, seven or nine hex digits and a tab-separated name |
| [JSON](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.json) · [compact JSON](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.min.json) | Display prefixes as keys, native arrays for sources and aliases |
| [XML](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.xml) | One entry per prefix |
| [SQLite](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.db) · [SQLite/D1 SQL](https://dagnazty.github.io/OUI-Master-Database/LISTS/import-to-d1.sql) | Indexed oui_registry table. Import SQL into an empty database. |
| [Manifest](api/v3/index.json) · [SHA256SUMS](LISTS/SHA256SUMS) | Current date, source hashes, compressed catalogs, downloads and versioned ZIP |

Full fields are oui, manufacturer, registry, short_name, device_type, registered_date, address, country, sources, prefix_bits and aliases. Tabular formats use a plus sign between sources and a JSON array for aliases.

## Static API

Base URL is [https://dagnazty.github.io/OUI-Master-Database/api/](https://dagnazty.github.io/OUI-Master-Database/api/index.json).

- [Legacy index](api/index.json) lists populated first-byte files, their actual sizes and the original m, s, t, c fields. Some files exceed 1 MB. Legacy keys now use one canonical spelling per assignment.
- [Version 3 index](api/v3/index.json) lists current counts, quality indicators, file lengths, SHA-256 digests, the field order of the compressed catalogs and previous Git revisions.
- [Version 3 pages](api/v3/pages.json) lists sorted partitions with inclusive first and last prefix, byte count, digest and relative path. Each file is at most 48 KiB on disk. Allow extra memory when parsing JSON.
- [History](api/v3/details.json.gz) contains the registered address, observed change events and current community source names for each prefix. Earlier names may belong to a previous assignee.
- [Format notes](examples/README.md) describe compatibility and limitations.

## Refresh and verification

Monday at 08:17 UTC is the scheduled refresh time. The [workflow](.github/workflows/update-database.yml) can also run on demand. It validates inputs, compares source counts, builds all formats in a temporary directory, imports the SQL into a fresh SQLite database and cross-checks exports before publishing one commit. Failed checks leave the published snapshot in place. Git history preserves dated downloads. The app reads the v3 manifest for newer releases.

Python 3.10 or newer and curl are sufficient. From the repository root run the following commands.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/registry.py fetch
python3 scripts/registry.py build
python3 -m unittest discover -s tests -v
(cd LISTS && sha256sum -c SHA256SUMS)
```

Node 20+ users can run `npm run refresh`. The original shell and Node entry points still work. On Windows, run `update-database.bat` with the Python launcher and curl installed. To reproduce a snapshot using the included sources, run `REBUILD=1 python3 scripts/registry.py build` on a clean checkout.

## Credits and corrections

Maintained by [dagnazty](https://dagnazty.dev/) from the [original Ringmast4r project](https://github.com/Ringmast4r/OUI-Master-Database). Data comes from [IEEE Registration Authority](https://standards.ieee.org/products-programs/regauth/), [Wireshark](https://www.wireshark.org/download/automated/data/manuf.gz), [Nmap](https://github.com/nmap/nmap/blob/master/nmap-mac-prefixes) and [HDM Mac-Tracker](https://github.com/hdm/mac-tracker). Consult each upstream source for its terms. The original code credits remain with their authors.

[Suggest a correction](https://github.com/dagnazty/OUI-Master-Database/issues/new?template=correction.md) with the registered prefix and a public source. Please omit full device addresses and personal details.
