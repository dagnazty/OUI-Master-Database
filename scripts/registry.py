"""Build the registry with only Python 3.10+ and the standard library."""

import collections, csv, datetime as dt, gzip, hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, unicodedata, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

if __package__:
    from . import atlas
else:
    import atlas

ROOT = Path(__file__).resolve().parents[1]
REG = {
    "mal": ("MA-L", 6, 38000),
    "mam": ("MA-M", 7, 6000),
    "mas": ("MA-S", 9, 6700),
    "iab": ("IAB", 9, 4500),
    "cid": ("CID", 6, 200),
}
URLS = {
    k: "https://standards-oui.ieee.org/" + v
    for k, v in zip(
        REG,
        [
            "oui/oui.csv",
            "oui28/mam.csv",
            "oui36/oui36.csv",
            "iab/iab.csv",
            "cid/cid.csv",
        ],
    )
}
URLS.update(
    wireshark="https://www.wireshark.org/download/automated/data/manuf.gz",
    nmap="https://raw.githubusercontent.com/nmap/nmap/master/nmap-mac-prefixes",
    history="https://raw.githubusercontent.com/hdm/mac-tracker/main/data/macs.json",
)
FILES = {k: "ieee_" + k + ".csv" for k in REG}
FILES.update(
    wireshark="wireshark_manuf.txt",
    nmap="nmap_prefixes.txt",
    history="mac_tracker_history.json",
)
FIELDS = (
    "oui manufacturer registry short_name device_type registered_date address country sources prefix_bits aliases".split()
    + atlas.FIELDS
)
CODES = set(
    (
        "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW"
    ).split()
)
BASE = "https://dagnazty.github.io/OUI-Master-Database/"
RAW = "https://raw.githubusercontent.com/dagnazty/OUI-Master-Database/"
LEGACY = "51e4e4764243c298287cf1b451dec9ca125909ec"
LEGACY_DAY = "2025-12-28"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def clean(v):
    return " ".join(unicodedata.normalize("NFC", v or "").split())


def key_of(raw):
    val, _, mask = raw.strip().upper().partition("/")
    val = val.replace(":", "").replace("-", "")
    check(re.fullmatch(r"[0-9A-F]+", val), f"Invalid prefix {raw}")
    if mask:
        check(mask in ("24", "28", "36"), f"Invalid mask {raw}")
        n = int(mask) // 4
        check(
            len(val) in {n, n + n % 2, 12} and not val[n:].strip("0"),
            f"Misaligned {raw}",
        )
        val = val[:n]
    check(len(val) in (6, 7, 9), f"Invalid width {raw}")
    return val


def display(k):
    return ":".join(k[i : i + 2] for i in range(0, len(k), 2))


def country(address):
    # The registry places the country immediately before the postal code.
    for word in reversed(address.upper().split()[-4:]):
        if word == "UK":
            return "GB"
        if word in CODES:
            return word
        if len(word) > 3 and word.isalpha():
            break
    return None


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump(obj) + "\n", encoding="utf8")


def packed(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f, gzip.GzipFile(
        fileobj=f, filename="", mode="wb", mtime=0, compresslevel=6
    ) as stream:
        stream.write(dump(obj).encode())
    return dict(
        path="api/" + path.parent.name + "/" + path.name,
        bytes=path.stat().st_size,
        sha256=sha(path),
    )


def unpack(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def read_ieee(path, id):
    registry, width, minimum = REG[id]
    with path.open(encoding="utf-8-sig", newline="") as f:
        csvrows = csv.reader(f, strict=True)
        check(
            next(csvrows)
            == ["Registry", "Assignment", "Organization Name", "Organization Address"],
            f"{id} header changed",
        )
        for reg, raw, name, addr in csvrows:
            k = key_of(raw)
            check(
                len(k) == width and registry == reg and clean(name),
                f"Invalid {registry} row {raw}",
            )
            yield k, clean(name), reg, clean(addr)


def read_community(path, id):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if id == "wireshark":
                raw, short, name = line.rstrip("\n").split("\t", 2)
            else:
                raw, name = line.split(None, 1)
                short = ""
            check(clean(name) or clean(short), f"{id} missing name")
            yield key_of(raw), clean(name) or clean(short), clean(short)


def read_history(path):
    raw = json.loads(path.read_bytes())
    check(len(raw) > 55000, "History incomplete")
    out = {}
    for key, events in raw.items():
        k = key_of(key)
        ordered = []
        for e in events:
            check(e["t"] in ("add", "change", "delete"), "Invalid history event")
            date = dt.date.fromisoformat(e["d"]).isoformat()
            ordered.append([date, e["t"], clean(e.get("o"))])
        out[k] = sorted(ordered, key=lambda x: x[0])
    return out


def add_alias(r, v):
    if v and v.casefold() != r["manufacturer"].casefold() and v not in r["aliases"]:
        r["aliases"].append(v)


def entry(k, name, registry, address, source):
    # No device type is inferred from an organization name.
    return dict(
        oui=display(k),
        manufacturer=name,
        registry=registry,
        short_name=None,
        device_type=None,
        registered_date=None,
        address=address or None,
        country=country(address),
        sources=[source],
        prefix_bits=len(k) * 4,
        aliases=[],
    )


def load(src):
    rows, issues, health, variants = {}, {}, {}, {}
    for id in FILES:
        path = src / FILES[id]
        count = 0
        if id in REG:
            for k, name, reg, addr in read_ieee(path, id):
                if k in rows:
                    check(rows[k]["registry"] == reg, "Incompatible assignment types")
                    issues.setdefault(k, [rows[k]["manufacturer"]]).append(name)
                    add_alias(rows[k], name)
                else:
                    rows[k] = entry(k, name, reg, addr, "IEEE")
                count += 1
            check(count >= REG[id][2], id + " below expected size")
        elif id == "history":
            history = read_history(path)
            count = len(history)
        else:
            label = "Wireshark" if id == "wireshark" else "Nmap"
            for k, name, short in read_community(path, id):
                if k not in rows:
                    rows[k] = entry(k, name, "Community", "", label)
                r = rows[k]
                if label not in r["sources"]:
                    r["sources"].append(label)
                if short:
                    r["short_name"] = short
                add_alias(r, name)
                variants.setdefault(k, {})[label] = name
                count += 1
            check(count >= dict(wireshark=55000, nmap=48000)[id], id + " incomplete")
        health[id] = dict(entries=count, sha256=sha(path), url=URLS[id])
    for k, r in rows.items():
        events = history.get(k, [])
        r["registered_date"] = next((d for d, t, n in events if t == "add"), None)
        for d, t, n in events:
            add_alias(r, n)
    return dict(sorted(rows.items())), history, health, issues, variants


def download():
    target = ROOT / "sources"
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".sources-") as temp:
        stage = Path(temp)
        for id, url in URLS.items():
            p = stage / FILES[id]
            print("Fetching", id, flush=True)
            # Upstream publishes this file weekly. Reuse our verified copy between releases.
            cache = target / "wireshark.json"
            if id == "wireshark" and cache.exists() and (target / p.name).exists():
                meta = json.loads(cache.read_bytes())
                age = dt.datetime.now(dt.timezone.utc).date() - dt.date.fromisoformat(
                    meta["date"]
                )
                if 0 <= age.days < 7 and sha(target / p.name) == meta["sha256"]:
                    shutil.copy2(target / p.name, p)
                    continue
            subprocess.run(
                [
                    "curl",
                    "--proto",
                    "=https",
                    "-fsSL",
                    "--retry",
                    "3",
                    "--connect-timeout",
                    "20",
                    "--max-time",
                    "150",
                    "-o",
                    str(p),
                    url,
                ],
                check=True,
            )
            if id == "wireshark":
                p.write_bytes(gzip.decompress(p.read_bytes()))
                save(
                    stage / "wireshark.json",
                    dict(
                        date=dt.datetime.now(dt.timezone.utc).date().isoformat(),
                        sha256=sha(p),
                    ),
                )
        load(stage)
        target.mkdir(exist_ok=True)
        for f in stage.iterdir():
            os.replace(f, target / f.name)
        save(
            target / "fetched.json",
            {
                "date": dt.datetime.now(dt.timezone.utc).date().isoformat(),
                "hashes": {k: sha(target / p) for k, p in FILES.items()},
            },
        )


def materialize(r):
    row = dict(
        r,
        sources="+".join(r["sources"]),
        aliases=dump(r["aliases"]),
        registrant_history=dump(r["registrant_history"]),
    )
    return tuple(row[k] for k in FIELDS)


def exports(out, rows, day, active):
    out.mkdir(parents=True, exist_ok=True)
    for ext, delim in [("csv", ","), ("tsv", "\t")]:
        with (out / ("master_oui." + ext)).open("w", encoding="utf8", newline="") as f:
            w = csv.writer(f, delimiter=delim, lineterminator="\n")
            w.writerow(FIELDS)
            w.writerows(materialize(r) for r in rows.values())
    jsonmap = {
        r["oui"]: {k: v for k, v in r.items() if k != "oui"} for r in rows.values()
    }
    save(out / "master_oui.min.json", jsonmap)
    (out / "master_oui.json").write_text(
        json.dumps(jsonmap, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    with (out / "master_oui.txt").open("w", encoding="utf8", newline="\n") as f:
        f.write(
            f"# OUI Atlas {day} (retired assignments excluded)\n# Prefix (6, 7 or 9 hex digits)\tOrganization\n"
        )
        for k, r in active.items():
            f.write(k + "\t" + r["manufacturer"] + "\n")
    with (out / "master_oui.xml").open("w", encoding="utf8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<oui_database>\n')
        for r in rows.values():
            f.write(
                "<entry>"
                + "".join(
                    f'<{k}>{escape(str(v if v is not None else ""))}</{k}>'
                    for k, v in zip(FIELDS, materialize(r))
                )
                + "</entry>\n"
            )
        f.write("</oui_database>\n")
    cols = ", ".join(
        k
        + (" INTEGER" if k == "prefix_bits" else " TEXT")
        + (" PRIMARY KEY" if k == "oui" else "")
        for k in FIELDS
    )
    ddl = "CREATE TABLE oui_registry (" + cols + ");\n"
    indexes = "".join(
        "CREATE INDEX idx_" + k + " ON oui_registry(" + k + ");\n"
        for k in (
            "manufacturer",
            "registry",
            "registered_date",
            "country",
            "short_name",
            "organization",
            "status",
            "industry",
        )
    )
    db = sqlite3.connect(out / "master_oui.db")
    db.execute(ddl)
    with db:
        db.executemany(
            "INSERT INTO oui_registry VALUES (" + ",".join("?" * len(FIELDS)) + ")",
            (materialize(r) for r in rows.values()),
        )
    db.executescript(indexes)
    db.close()
    atlas.directory_export(out, rows)
    with (out / "master_oui.ndjson").open("w", encoding="utf8", newline="\n") as stream:
        for r in rows.values():
            stream.write(dump(r) + "\n")
    with (out / "master_oui.csv.gz").open("wb") as raw, gzip.GzipFile(
        filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6
    ) as gz:
        gz.write((out / "master_oui.csv").read_bytes())

    def quote(v):
        if v is None:
            return "NULL"
        if isinstance(v, int):
            return str(v)
        return "'" + v.replace("'", "''") + "'"

    with (out / "import-to-d1.sql").open("w", encoding="utf8", newline="\n") as f:
        f.write(
            "-- Full snapshot for a new database. Import into an empty database.\n"
            + ddl
        )
        block = []
        size = 0
        for r in rows.values():
            literal = "(" + ",".join(map(quote, materialize(r))) + ")"
            length = len(literal.encode()) + 2
            check(length < 90000, "Oversized SQL row")
            if size + length > 90000 or len(block) >= 60:
                f.write("INSERT INTO oui_registry VALUES\n" + ",\n".join(block) + ";\n")
                block = []
                size = 0
            block.append(literal)
            size += length
        if block:
            f.write("INSERT INTO oui_registry VALUES\n" + ",\n".join(block) + ";\n")
        f.write(indexes)


def make_api(out, rows):
    """Keep the v1 routes. Bound v3 pages by encoded size, not prefix popularity."""
    v3 = out / "v3"
    data = v3 / "pages"
    data.mkdir(parents=True)
    groups = collections.defaultdict(dict)
    parts = []
    part = {}

    def flush():
        fn = f"{len(parts):03d}.json"
        p = data / fn
        save(p, part)
        check(p.stat().st_size <= 49152, "Oversized page")
        parts.append(
            dict(
                path="pages/" + fn,
                first=next(iter(part)),
                last=next(reversed(part)),
                bytes=p.stat().st_size,
                sha256=sha(p),
            )
        )

    budget = 2
    for k, r in rows.items():
        groups[k[:2]][r["oui"]] = dict(
            m=r["manufacturer"], s=r["short_name"], t=r["device_type"], c=r["country"]
        )
        item = [r["manufacturer"], r["registry"], r["country"]]
        size = len(dump({k: item}).encode())
        if budget + size > 49152:
            flush()
            budget = 2
            part = {}
        part[k] = item
        budget += size
    if part:
        flush()
    count = 0
    sizes = {}
    for name, group in groups.items():
        path = out / (name + ".json")
        save(path, group)
        sizes[name] = path.stat().st_size
        count += len(group)
    check(len(rows) == count, "API record loss")
    return sizes, parts


def compact(rows):
    return [
        [
            k,
            r["manufacturer"],
            r["registry"],
            r["country"],
            r["short_name"],
            r["registered_date"],
            "+".join(r["sources"]),
            r["aliases"],
        ]
        for k, r in rows.items()
    ]


def legacy():
    # Compare original IEEE names, before the v2 community-name substitution.
    old = {}
    try:
        for id in REG:
            b = subprocess.check_output(
                ["git", "show", LEGACY + ":sources/" + FILES[id]], cwd=ROOT
            )
            reader = csv.reader(io.StringIO(b.decode("utf-8-sig")))
            next(reader)
            for reg, k, name, addr in reader:
                old.setdefault(k, entry(k, clean(name), reg, clean(addr), "IEEE"))
    except subprocess.CalledProcessError:
        raise ValueError(
            "The initial migration requires the 2025 baseline in Git history"
        )
    src = json.loads(
        subprocess.check_output(
            ["git", "show", LEGACY + ":LISTS/master_oui.min.json"], cwd=ROOT
        )
    )
    for raw, r in src.items():
        k = key_of(raw)
        if k not in old:
            old[k] = entry(k, r["manufacturer"], "Community", "", "Nmap")
        record = old[k]
        for name in r["sources"]:
            if name not in record["sources"]:
                record["sources"].append(name)
        if r["short_name"]:
            record["short_name"] = r["short_name"]
        if r["registered_date"]:
            record["registered_date"] = r["registered_date"]
        add_alias(record, r["manufacturer"])
    check(len(old) == 56439, "Baseline mismatch")
    return compact(dict(sorted(old.items())))


def compare(old, new):
    a = {r[0]: r for r in old}
    b = {r[0]: r for r in new}
    changes = {"added": [], "removed": [], "changed": []}
    for k in sorted(a.keys() | b.keys()):
        if k not in a:
            changes["added"].append([k, b[k][1]])
        elif k not in b:
            changes["removed"].append([k, a[k][1]])
        elif a[k][1:4] != b[k][1:4]:
            changes["changed"].append([k, b[k][1], a[k][1]])
    return changes


def validate(stage, rows, active):
    out = stage / "LISTS"
    keys = [r["oui"] for r in rows.values()]
    data = {r["oui"]: {k: v for k, v in r.items() if k != "oui"} for r in rows.values()}
    for ext in ("json", "min.json"):
        check(
            json.loads((out / ("master_oui." + ext)).read_bytes()) == data,
            ext + " mismatch",
        )
    for ext, sep in [("csv", ","), ("tsv", "\t")]:
        with (out / ("master_oui." + ext)).open(encoding="utf8", newline="") as f:
            reader = csv.reader(f, delimiter=sep)
            check(next(reader) == FIELDS, "column mismatch")
            for r in rows.values():
                check(
                    next(reader)
                    == [str(x) if x != None else "" for x in materialize(r)],
                    ext + " mismatch",
                )
            check(next(reader, None) == None, "Trailing rows")
    txt = (out / "master_oui.txt").read_text(encoding="utf8").splitlines()[2:]
    check(txt == [k + "\t" + r["manufacturer"] for k, r in active.items()], "Lossy TXT")
    it = iter(rows.values())
    for _, el in ET.iterparse(out / "master_oui.xml", events=("end",)):
        if el.tag == "entry":
            check(
                [e.text or "" for e in el]
                == [str(x) if x != None else "" for x in materialize(next(it))],
                "XML mismatch",
            )
            el.clear()
    check(next(it, None) is None, "Missing XML records")
    for path in (str(out / "master_oui.db"), ":memory:"):
        con = sqlite3.connect(path)
        if path == ":memory:":
            con.executescript((out / "import-to-d1.sql").read_text(encoding="utf8"))
        check(
            con.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
            "SQLite integrity",
        )
        got = con.execute("SELECT * FROM oui_registry ORDER BY oui")
        check(
            all(x == materialize(r) for x, r in zip(got, rows.values(), strict=True)),
            "SQL data mismatch",
        )
        con.close()
    for base in [stage / "api", stage / "api/v3/pages"]:
        allkeys = []
        for p in sorted(base.glob("*.json")):
            if p.name == "index.json":
                continue
            allkeys.extend(key_of(k) for k in json.loads(p.read_bytes()))
        check(sorted(allkeys) == list(active), "API mismatch " + str(base))
    check(
        gzip.decompress((out / "master_oui.csv.gz").read_bytes())
        == (out / "master_oui.csv").read_bytes(),
        "CSV gzip mismatch",
    )
    with (out / "master_oui.ndjson").open(encoding="utf8") as f:
        check(
            all(
                json.loads(line) == r for line, r in zip(f, rows.values(), strict=True)
            ),
            "NDJSON mismatch",
        )
    with (out / "deregistered.csv").open(encoding="utf8") as f:
        retired = {key_of(r["oui"]): r["deregistered_date"] for r in csv.DictReader(f)}
        check(
            retired
            == {k: r["deregistered_date"] for k, r in rows.items() if k not in active},
            "Retired records mismatch",
        )
    with (out / "organizations.csv").open(encoding="utf8") as f:
        check(
            {r["organization"] for r in csv.DictReader(f)} == set(atlas.grouped(rows)),
            "Organization mismatch",
        )
    print(
        "Ten exports, both active APIs, historic registrations and organization directory passed."
    )


def build():
    src = ROOT / "sources"
    fetched = json.loads((src / "fetched.json").read_bytes())
    day = dt.date.fromisoformat(fetched["date"]).isoformat()
    rows, history, health, issues, variants = load(src)
    check(
        fetched["hashes"] == {k: r["sha256"] for k, r in health.items()},
        "Mixed source snapshots. Run the downloader again.",
    )
    latest = ROOT / "api/v3/index.json"
    last = json.loads(latest.read_bytes()) if latest.exists() else None
    if last:
        for id, h in health.items():
            check(
                h["entries"] >= last["sources"][id]["entries"] * 0.98,
                f"Unexpected loss of {id}",
            )
        check(day >= last["date"], "Older than the latest release")
        if (
            (ROOT / "api/v4/index.json").exists()
            and last["sources"] == health
            and last["date"] == day
            and not os.getenv("REBUILD")
        ):
            print("Already current.")
            return
    check(
        rows.get("0055DA0", {}).get("registry") == "MA-M" and len(rows) > 55000,
        "Sanity check failed",
    )
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".build-") as temp:
        stage = Path(temp)
        out = stage / "LISTS"
        api = stage / "api"
        v3 = api / "v3"
        allrows, directory = atlas.prepare(rows, history, entry, issues)
        enriched = atlas.report(allrows, directory)
        exports(out, allrows, day, rows)
        sizes, shards = make_api(api, rows)
        olddir = ROOT / "api/v3"
        if last:
            archive = list(last["archive"])
            old = unpack(olddir / "catalog.json.gz")
            if last["date"] != day:
                commit = subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
                ).strip()
                check(re.fullmatch(r"[a-f0-9]{40}", commit), "Missing revision")
                archive.insert(
                    0,
                    dict(
                        date=last["date"],
                        ref=commit,
                        total=last["total"],
                        catalog=last["catalog"],
                    ),
                )
            else:
                old = unpack(olddir / "previous.json.gz")
        else:
            old = legacy()
            archive = [
                dict(
                    date=LEGACY_DAY,
                    ref=LEGACY,
                    total=len(old),
                    catalog=packed(v3 / "baseline.json.gz", old),
                )
            ]
        if last:
            shutil.copy2(olddir / "baseline.json.gz", v3 / "baseline.json.gz")
        current = compact(rows)
        diff = compare(old, current)
        check(len(diff["removed"]) < len(old) * 0.02, "Unexpected removal count")
        catalog = packed(v3 / "catalog.json.gz", current)
        previous = packed(v3 / "previous.json.gz", old)
        details = packed(
            v3 / "details.json.gz",
            {
                k: [r["address"], history.get(k, []), variants.get(k, {})]
                for k, r in rows.items()
            },
        )
        counts = {k: len(v) for k, v in diff.items()}
        registry = dict(collections.Counter(r["registry"] for r in rows.values()))
        dates = collections.Counter(
            r["registered_date"][:4] for r in rows.values() if r["registered_date"]
        )
        extra = sum(r["registry"] == "Community" for r in rows.values())
        stats = dict(
            total=len(rows),
            registries=registry,
            organizations=len(
                {
                    r["manufacturer"].casefold()
                    for r in rows.values()
                    if r["manufacturer"].lower()
                    not in ("private", "ieee registration authority")
                }
            ),
            missingCountry=sum(not r["country"] for r in rows.values()),
            missingDate=sum(not r["registered_date"] for r in rows.values()),
            countries=len({r["country"] for r in rows.values() if r["country"]}),
            byYear=dict(sorted(dates.items())),
            communityOnly=extra,
            ieeeConflicts=issues,
            multiSource=sum(len(r["sources"]) > 1 for r in rows.values()),
            alternateNames=sum(bool(r["aliases"]) for r in rows.values()),
            merged=sum(h["entries"] for k, h in health.items() if k != "history")
            - len(rows),
        )
        save(
            api / "index.json",
            dict(
                version=day,
                total_ouis=len(rows),
                files=len(sizes),
                prefixes=list(sizes),
                sizes=sizes,
                base_url=BASE + "api/",
                usage=dict(
                    fields={
                        "m": "manufacturer",
                        "s": "short_name",
                        "t": "device_type",
                        "c": "country",
                    }
                ),
                v3="v3/index.json",
                v4="v4/index.json",
            ),
        )
        save(
            v3 / "pages.json",
            dict(
                date=day, fields=["manufacturer", "registry", "country"], pages=shards
            ),
        )
        validate(stage, allrows, rows)
        v4 = api / "v4"
        v4.mkdir(exist_ok=True)
        v4latest = ROOT / "api/v4/index.json"
        previous4 = old
        archive4 = archive
        if v4latest.exists():
            last4 = json.loads(v4latest.read_bytes())
            archive4 = list(last4["archive"])
            if last4["date"] != day:
                previous4 = unpack(v4latest.parent / "catalog.json.gz")
                archive4.insert(
                    0,
                    dict(
                        date=last4["date"],
                        ref=commit,
                        total=last4["total"],
                        catalog=last4["catalog"],
                    ),
                )
            else:
                previous4 = unpack(v4latest.parent / "previous.json.gz")
        check(
            len(allrows) == len(rows) + enriched["statuses"]["deregistered"],
            "Status count mismatch",
        )
        full = atlas.extend_catalog(compact(allrows), allrows)
        bundle = dict(
            catalog=packed(v4 / "catalog.json.gz", full),
            previous=packed(v4 / "previous.json.gz", previous4),
            details=packed(
                v4 / "details.json.gz",
                {
                    k: [r["address"], history.get(k, []), variants.get(k, {})]
                    for k, r in allrows.items()
                },
            ),
        )
        check(
            unpack(v4 / "catalog.json.gz") == full
            and len(unpack(v4 / "details.json.gz")) == len(full),
            "Atlas snapshot drift",
        )
        save(
            out / "quality.json",
            dict(date=day, sources=health, **stats, atlas=enriched),
        )
        save(out / "changes.json", dict(date=day, previous=archive[0]["date"], **diff))
        summary = f"""OUI Atlas • {day}
Unique prefixes: {len(allrows):,}
Currently listed by IEEE: {enriched['statuses']['current']:,}
Deregistered: {enriched['statuses']['deregistered']:,}
Organization groups: {enriched['namedOrganizations']:,}
With industry and product context: {enriched['classified']:,}
Unknown category: {enriched['confidence']['unknown']:,}
Active and community records: {len(rows):,}
IEEE address blocks: {len(rows)-extra-registry['CID']:,}
Company IDs: {registry['CID']:,}
Community records: {extra}
Distinct current name spellings (case insensitive): {stats['organizations']:,}
Previous snapshot: {archive[0]['date']}
Added: {counts['added']:,}   Removed: {counts['removed']:,}   Changed: {counts['changed']:,}
Repeated source rows combined: {stats['merged']:,}
Conflicting IEEE prefixes: {len(issues)}
Missing country: {stats['missingCountry']:,}   Missing first observation: {stats['missingDate']:,}
"""
        (out / "stats.txt").write_text(summary, encoding="utf8")
        files = sorted(p for p in out.iterdir() if p.is_file())
        with zipfile.ZipFile(
            out / ("registry-" + day + ".zip"),
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=6,
        ) as z:
            for p in files:
                if (
                    p.suffix in [".csv", ".txt", ".json"]
                    and p.name != "master_oui.json"
                ):
                    info = zipfile.ZipInfo(
                        p.name, dt.date.fromisoformat(day).timetuple()[:3] + (0, 0, 0)
                    )
                    z.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        files = sorted(out.iterdir())
        downloads = {p.name: dict(bytes=p.stat().st_size, sha256=sha(p)) for p in files}
        (out / "SHA256SUMS").write_text(
            "".join(v["sha256"] + "  " + f + "\n" for f, v in downloads.items()),
            encoding="utf8",
        )
        save(
            v3 / "index.json",
            dict(
                schema=3,
                date=day,
                **stats,
                sources=health,
                downloads=downloads,
                catalog=catalog,
                previous=previous,
                details=details,
                archive=archive,
                changes=counts,
                highlights={k: v[:8] for k, v in diff.items()},
                fields=[
                    "prefix",
                    "organization",
                    "registry",
                    "country",
                    "short_name",
                    "first_seen",
                    "sources",
                    "aliases",
                ],
            ),
        )
        check(unpack(v3 / "catalog.json.gz") == current, "Catalog verification failed")
        manifest = json.loads((v3 / "index.json").read_bytes())
        manifest.update(
            schema=4,
            total=len(allrows),
            active=len(rows),
            atlas=enriched,
            archive=archive4,
            **bundle,
        )
        manifest["fields"] += [
            "organization_name",
            "status",
            "deregistered_date",
            "industry",
            "product_category",
            "classification_confidence",
            "classification_source",
            "name_source",
        ]
        manifest["fields"][1] = "registrant_raw"
        save(v4 / "index.json", manifest)
        for name in ("api", "LISTS"):
            target = ROOT / name
            # Replace only generated assets. Publish a single Git revision after both directories pass.
            if name == "api":
                for p in target.glob("??.json"):
                    if not (api / p.name).exists():
                        p.unlink()
                if (target / "v3/pages").exists():
                    shutil.rmtree(target / "v3/pages")
            else:
                for p in target.glob("registry-????-??-??.zip"):
                    if not (out / p.name).exists():
                        p.unlink()
            shutil.copytree(stage / name, target, dirs_exist_ok=True)
        print(summary)


if __name__ == "__main__":
    {"build": build, "fetch": download}[sys.argv[1] if len(sys.argv) > 1 else "build"]()
