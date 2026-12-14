"""Build a reproducible, data-only reference from one reviewed upstream revision."""

import gzip
import hashlib
import json
import pathlib
import sys
import subprocess

root = pathlib.Path(__file__).resolve().parents[1]
revision = "7719629f0ca91c403eb3b9afcb33b8cb2d63f830"
digest = "10b107a35dba112cffade6907464aa205d939858d0bcc14c61a15f03fcfd8d65"
url = f"https://raw.githubusercontent.com/Ringmast4r/OUI-Master-Database/{revision}/data/organizations.json"


def main():
    raw = (
        pathlib.Path(sys.argv[1]).read_bytes()
        if len(sys.argv) > 1
        else subprocess.check_output(
            ["curl", "--proto", "=https", "--fail", "-LsS", url]
        )
    )
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected organization reference digest")
    data = json.loads(raw)
    selected = {k: data[k] for k in ["generated", "raw", "types"]}
    selected.update(revision=revision, digest=digest)
    path = root / "data" / "organizations.json.gz"
    with path.open("wb") as f, gzip.GzipFile(
        fileobj=f, filename="", mode="wb", mtime=0, compresslevel=7
    ) as gz:
        gz.write(
            json.dumps(
                selected, ensure_ascii=False, separators=(",", ":"), sort_keys=True
            ).encode()
        )


if __name__ == "__main__":
    main()
