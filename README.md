# OUI Atlas

[![OUI Atlas, a searchable MAC prefix registry](https://dagnazty.dev/oui/preview.png)](https://dagnazty.dev/oui/)

[![Current snapshot](docs/snapshot.svg)](LISTS/stats.txt)
[![Refresh status](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/update-database.yml/badge.svg)](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/update-database.yml)
[![Site checks](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/screenshots.yml/badge.svg)](https://github.com/dagnazty/OUI-Master-Database/actions/workflows/screenshots.yml)
[![Latest release](https://img.shields.io/github/v/release/dagnazty/OUI-Master-Database?display_name=tag)](https://github.com/dagnazty/OUI-Master-Database/releases)

**[Open OUI Atlas](https://dagnazty.dev/oui/)** · [Directory](https://dagnazty.dev/oui/#directory) · [Changes](https://dagnazty.dev/oui/#changes) · [Downloads](https://dagnazty.dev/oui/#downloads) · [Quick start](QUICK-START.md)

Search the public IEEE registries, follow name changes and compare weekly snapshots. The web app runs searches locally. Shared record links contain only the public registration prefix. Choose **Downloads → Save site offline** to keep the catalog, histories and the previous comparison on your device.

OUI Atlas is [dagnazty’s](https://dagnazty.dev/) fork of [Ringmast4r’s OUI Master Database](https://github.com/Ringmast4r/OUI-Master-Database). The project keeps the original repository name and existing download URLs.

## Explore the database

| [Organization profiles](https://dagnazty.dev/oui/#org?q=Espressif) | [Registry insights](https://dagnazty.dev/oui/#insights) |
| --- | --- |
| [![Espressif profile with evidence and registered names](docs/profile.png)](docs/profile.png) | [![Interactive chart and sources](docs/insights.png)](docs/insights.png) |
| Compare registered names, company sources and product categories. | Choose a year, review conflicts and explore retired records. |

[Desktop preview](docs/atlas.png) · [Mobile preview](docs/mobile.png) · [Latest release notes](RELEASE.md) · [Quality report](LISTS/quality.json)

## Coverage compared with the original

The [v4.0.0 release](https://github.com/dagnazty/OUI-Master-Database/releases/tag/v4.0.0) and the [upstream CSV at 7719629](https://github.com/Ringmast4r/OUI-Master-Database/blob/7719629f0ca91c403eb3b9afcb33b8cb2d63f830/LISTS/master_oui.csv) matched on every prefix, its length, its status and each reported deregistration date on December 14, 2026.

| Snapshot measure | Ringmast4r | OUI Atlas v4.0.0 |
| --- | ---: | ---: |
| Current IEEE registrations | 59,557 | 59,557 |
| Legacy records | 4 | 4 |
| Deregistered records | 94 | 94 |
| **Distinct prefixes** | **59,655** | **59,655** |

Atlas labels the four legacy entries as `Community` in the registry field. Upstream labels them MA-L. The [comparison script](tools/compare-registries.py) reports those differences separately. To reproduce the comparison, supply the two CSV exports in order with `python3 tools/compare-registries.py upstream.csv atlas.csv`. Use the linked revisions for the figures above. [Current counts](LISTS/stats.txt) may change weekly.

The first Atlas release groups 32,556 named organizations, including 1,251 with more than one registered spelling. It preserves the registrant alongside the profile name. In the [Espressif example](https://dagnazty.dev/oui/#org?q=Espressif), 386 registrations appear under one profile.

### Interpreting the data

- Filter **status** by `current` for IEEE records, `legacy` for community-only records and `deregistered` for history. The text list and earlier APIs exclude retired records. The [changes view](https://dagnazty.dev/oui/#changes) compares current and legacy records only.
- For **names and history**, `manufacturer` and `registrant_raw` retain the registered name with normalized whitespace. `organization` groups names using the [reference and review rules](data/README.md). Mac-Tracker dates reflect observations. A new spelling alone cannot prove a transfer of ownership. The [quality report](LISTS/quality.json) flags conflicting names.
- The first release includes **product categories** for 31,772 records. Of these, 12,272 use company sources from [49 selected profiles](data/reviewed.csv). The remainder use the pinned upstream classification. Another 27,883 records have no supported category. The confidence rating applies to the organization’s portfolio. `device_type` stays empty because registrations cannot establish a product model.
- The **country** field comes from the registered address where available. It cannot locate a device.

| Registry | Assigned bits | EUI-48 block size |
| --- | ---: | ---: |
| MA-L | 24 | 16,777,216 |
| MA-M | 28 | 1,048,576 |
| MA-S and legacy IAB | 36 | 4,096 |
| CID | 24 | Company identifier only |
| Community | Varies | Reference only |

## Files

The [release ZIP](https://github.com/dagnazty/OUI-Master-Database/releases/latest) includes CSV, compact JSON, plain text, both directories and reports. The [downloads page](https://dagnazty.dev/oui/#downloads) links all ten formats, byte counts and SHA-256 digests. Read columns by name when migrating from v3. Version 4 adds historical rows and organization fields to the structured files.

| Download | Contents |
| --- | --- |
| [CSV](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.csv) · [Gzip CSV](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.csv.gz) · [TSV](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.tsv) | Import `oui` as text to preserve leading zeros. |
| [JSON](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.json) · [Compact JSON](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.min.json) · [NDJSON](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.ndjson) | Maps keyed by display prefix, or one complete record per line. |
| [SQLite](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.db) · [SQL](https://dagnazty.github.io/OUI-Master-Database/LISTS/import-to-d1.sql) | Indexed `oui_registry` table. Import the SQL into an empty SQLite or D1 database. |
| [XML](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.xml) · [Plain text](https://dagnazty.github.io/OUI-Master-Database/LISTS/master_oui.txt) | Full XML entries or a tab-separated prefix and name list without historical rows. |
| [Organization directory](LISTS/organizations.csv) · [Deregistered](LISTS/deregistered.csv) | Grouped profiles and historical registrations with dates. |

Tabular files encode `aliases` and `registrant_history` as JSON arrays and separate sources with a plus sign. The [v4 format notes](examples/README.md) explain the compressed catalogs. See [SHA256SUMS](LISTS/SHA256SUMS) for file integrity checks.

## Static API

Use the [v4 manifest](https://dagnazty.github.io/OUI-Master-Database/api/v4/index.json). It lists relative paths from the [project root](https://dagnazty.github.io/OUI-Master-Database/), catalog field order, previous snapshots, file sizes and hashes. Verify the compressed bytes before decompressing.

- [Catalog](api/v4/catalog.json.gz) contains current, legacy and historical rows. `total` covers all rows. `active` includes current and legacy entries. `atlas.statuses` gives each count separately.
- [Details](api/v4/details.json.gz) contains registered addresses, dated events and source names. [Previous](api/v4/previous.json.gz) supports release comparisons. Older snapshots can have fewer fields.
- [v3 index](api/v3/index.json), [v3 partitions](api/v3/pages.json) and the [first-byte index](api/index.json) preserve earlier layouts. V3 partitions are at most 48 KiB on disk. Some first-byte files exceed 1 MB.

## Refresh and verification

The [weekly workflow](.github/workflows/update-database.yml) runs on Mondays at 08:17 UTC and supports manual runs. It validates the eight registry inputs, rebuilds the exports, tests SQL imports and verifies checksums before publishing. The first release for a software version uses a version tag. Later snapshots use dated tags. The site checks for a newer manifest when it opens.

Use Python 3.10 or later and curl from the repository root.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/registry.py fetch
python3 scripts/registry.py build
python3 scripts/notes.py
python3 -m unittest discover -s tests -v
(cd LISTS && sha256sum -c SHA256SUMS)
```

To rebuild using the tracked sources, run `REBUILD=1 python3 scripts/registry.py build` on a clean checkout. Node 20+ users can run `npm run refresh`. Windows users can use `update-database.bat` with the Python launcher and curl. The [website checks](.github/workflows/screenshots.yml) verify desktop and mobile views and exercise history and comparison after disconnecting.

## Credits and corrections

Thanks to [Ringmast4r](https://github.com/Ringmast4r/OUI-Master-Database) for the original code, data integration and organization map. [Reference provenance and licensing](data/README.md) include the upstream attribution to hardware-devices.db. Registry inputs come from [IEEE](https://standards.ieee.org/products-programs/regauth/), [Wireshark](https://www.wireshark.org/download/automated/data/manuf.gz), [Nmap](https://github.com/nmap/nmap/blob/master/nmap-mac-prefixes) and [HDM Mac-Tracker](https://github.com/hdm/mac-tracker). Each source retains its own terms.

[Report a registration correction](https://github.com/dagnazty/OUI-Master-Database/issues/new?template=correction.md) or [suggest a profile update](https://github.com/dagnazty/OUI-Master-Database/issues/new?template=organization.md) with a public source. See [contribution guidelines](CONTRIBUTING.md). Please omit personal information and full device addresses.
