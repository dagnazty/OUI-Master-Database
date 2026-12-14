"""Historical registrations and organization-level context for OUI Atlas."""

import collections
import csv
import datetime
import gzip
import hashlib
import json
import re
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
REFERENCE = (
    "https://github.com/Ringmast4r/OUI-Master-Database/blob/{}/data/organizations.json"
)
FIELDS = "organization registrant_raw status deregistered_date registrant_history industry product_category classification_confidence classification_source name_source".split()
INDUSTRIES = {
    "Computer": "Computing",
    "Laptop": "Computing",
    "Server": "Computing",
    "Storage": "Computing",
    "Tablet": "Computing",
    "Printer": "Computing",
    "TV": "Consumer electronics",
    "Gaming": "Gaming",
    "Wearable": "Consumer electronics",
    "Phone": "Consumer electronics",
    "Audio": "Consumer electronics",
    "Media Player": "Consumer electronics",
    "Appliance": "Consumer electronics",
    "Camera": "Imaging",
    "Industrial": "Industrial technology",
    "Automotive": "Automotive",
    "Medical": "Healthcare technology",
    "Access Point": "Networking",
    "Switch": "Networking",
    "Router": "Networking",
    "Modem": "Telecommunications",
    "VoIP": "Telecommunications",
    "IoT": "Connected products",
    "Smart Home": "Connected products",
    "Thermostat": "Connected products",
}


def noname(name):
    return name.casefold() in {
        "private",
        "private (undisclosed ieee registrant)",
        "ieee registration authority",
        "unknown",
    }


def normalized(name):
    # Ignore typography only. Legal suffixes and regional qualifiers stay significant.
    return "".join(
        c for c in unicodedata.normalize("NFKC", name).casefold() if c.isalnum()
    )


class Directory:
    def __init__(self):
        ref = json.loads(gzip.decompress((DATA / "organizations.json.gz").read_bytes()))
        self.revision = ref["revision"]
        self.names = ref["raw"]
        self.types = ref["types"]
        self.variants = {}
        for spelling, company in self.names.items():
            key = normalized(spelling)
            if self.variants.setdefault(key, company) != company:
                self.variants[key] = None
        self.review = {}
        with (DATA / "reviewed.csv").open(encoding="utf-8", newline="") as f:
            for item in csv.DictReader(f):
                name = item["organization"]
                if (
                    name in self.review
                    or not all(item.values())
                    or not item["source"].startswith("https://")
                    or item["confidence"] not in ("high", "medium", "low")
                ):
                    raise ValueError("Invalid review for " + name)
                datetime.date.fromisoformat(item["reviewed"])
                self.review[name] = item

    def lookup(self, raw):
        if noname(raw):
            return raw, "Registry"
        if raw in self.names:
            return self.names[raw], "Ringmast4r · exact"
        key = normalized(raw)
        name = self.variants.get(key) if len(key) > 5 else None
        if name:
            return name, "Ringmast4r · typography"
        return raw, "Registry"

    def profile(self, name):
        if noname(name):
            return ("Unknown", "Unknown", "unknown", None)
        if name in self.review:
            v = self.review[name]
            return v["industry"], v["product_category"], v["confidence"], v["source"]
        t = self.types.get(name)
        if not t:
            return ("Unknown", "Unknown", "unknown", None)
        score = t["confidence"]
        if not 0 <= score <= 1:
            raise ValueError("Invalid source confidence")
        confidence = "high" if score >= 0.9 else "medium" if score >= 0.7 else "low"
        return (
            INDUSTRIES.get(t["type"], "Unknown"),
            t["type_id"].replace("-", " ").capitalize(),
            confidence,
            "Ringmast4r / " + t["source"] + " / " + str(score),
        )


def retired(history, present):
    for key, events in history.items():
        if key in present or not events or events[-1][1] != "delete":
            continue
        last = next((name for _, _, name in reversed(events) if name), None)
        if last:
            yield key, last, events[-1][0]


def prepare(current, history, make_entry, conflicts):
    directory = Directory()
    allrows = dict(current)
    for key, name, stamp in retired(history, current):
        registry = {6: "MA-L", 7: "MA-M", 9: "MA-S"}[len(key)]
        allrows[key] = make_entry(key, name, registry, "", "Mac-Tracker")
    for k, r in allrows.items():
        raw = r["manufacturer"]
        events = history.get(k, [])
        status = (
            "current"
            if "IEEE" in r["sources"]
            else "legacy" if k in current else "deregistered"
        )
        lineage = []
        for day, action, name in events:
            if name and (not lineage or lineage[-1] != name):
                lineage.append(name)
        if not lineage or lineage[-1] != raw:
            lineage.append(raw)
        if status == "deregistered":
            r["registered_date"] = next((d for d, t, n in events if t == "add"), None)
            r["aliases"] = list(dict.fromkeys(n for n in lineage if n != raw))
        company, method = directory.lookup(raw)
        if k in conflicts or status == "legacy":
            company, method = raw, (
                "Conflicting registry names" if k in conflicts else "Community"
            )
            sector, product, level, source = "Unknown", "Unknown", "unknown", None
        else:
            sector, product, level, source = directory.profile(company)
        r.update(
            organization=company,
            registrant_raw=raw,
            status=status,
            deregistered_date=events[-1][0] if status == "deregistered" else None,
            registrant_history=lineage,
            industry=sector,
            product_category=product,
            classification_confidence=level,
            classification_source=source,
            name_source=method,
        )
    return dict(sorted(allrows.items())), directory


def grouped(rows):
    groups = collections.defaultdict(list)
    for row in rows.values():
        if (
            not noname(row["organization"])
            and row["status"] != "legacy"
            and row["name_source"] != "Conflicting registry names"
        ):
            groups[row["organization"]].append(row)
    return groups


def report(rows, directory):
    groups = grouped(rows)
    counts = collections.Counter(r["status"] for r in rows.values())
    profile = collections.Counter(r["classification_confidence"] for r in rows.values())
    return dict(
        version="4.0.0",
        totalRecords=len(rows),
        statuses=dict(counts),
        namedOrganizations=len(groups),
        activeOrganizations=sum(
            any(r["status"] == "current" for r in rs) for rs in groups.values()
        ),
        multiNameGroups=sum(
            len({r["registrant_raw"] for r in rs}) > 1 for rs in groups.values()
        ),
        organizationReference=REFERENCE.format(directory.revision),
        organizationRevision=directory.revision,
        profilesReviewed=len(directory.review),
        classified=len(rows) - profile["unknown"],
        confidence=dict(profile),
        directSourceRecords=sum(
            (r["classification_source"] or "").startswith("https://")
            for r in rows.values()
        ),
        historyWithChanges=sum(len(r["registrant_history"]) > 1 for r in rows.values()),
        byIndustry=dict(
            collections.Counter(row["industry"] for row in rows.values()).most_common()
        ),
        retirementsByYear=dict(
            sorted(
                collections.Counter(
                    r["deregistered_date"][:4]
                    for r in rows.values()
                    if r["deregistered_date"]
                ).items()
            )
        ),
        featured=[
            dict(name=name, total=len(groups.get(name, [])))
            for name in ("Espressif", "Nintendo", "Raspberry Pi", "Texas Instruments")
        ],
    )


def directory_export(out, rows):
    groups = grouped(rows)
    counts = ["current", "deregistered"]
    profile = [
        "industry",
        "product_category",
        "classification_confidence",
        "classification_source",
    ]
    with (out / "organizations.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["organization", "registrants"] + counts + profile)
        for name, items in sorted(groups.items()):
            w.writerow(
                [
                    name,
                    json.dumps(
                        sorted({r["registrant_raw"] for r in items}), ensure_ascii=False
                    ),
                ]
                + [sum(r["status"] == s for r in items) for s in counts]
                + [items[0][k] for k in profile]
            )
    with (out / "deregistered.csv").open("w", encoding="utf8", newline="") as f:
        fields = [
            "oui",
            "registry",
            "status",
            "organization",
            "registrant_raw",
            "registered_date",
            "deregistered_date",
            "registrant_history",
        ]
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields)
        for r in rows.values():
            if r["status"] == "deregistered":
                w.writerow(
                    [
                        (
                            json.dumps(r[key], ensure_ascii=False)
                            if key == "registrant_history"
                            else r[key]
                        )
                        for key in fields
                    ]
                )


def extend_catalog(compact, rows):
    return [
        v
        + [
            rows[v[0]][key]
            for key in (
                "organization",
                "status",
                "deregistered_date",
                "industry",
                "product_category",
                "classification_confidence",
                "classification_source",
                "name_source",
            )
        ]
        for v in compact
    ]
