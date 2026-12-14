# Contributing to OUI Atlas

Use a [registry correction](https://github.com/dagnazty/OUI-Master-Database/issues/new?template=correction.md) for a public prefix, or [request an organization review](https://github.com/dagnazty/OUI-Master-Database/issues/new?template=organization.md) with an official product catalog or corporate source.

- Keep the original registrant text. Explain evidence for grouping legal entities, especially when a subsidiary shares its parent’s brand.
- Use the [reviewed directory](data/reviewed.csv) for editorial product labels. Include the source URL and review date. Avoid inferring a specific device from a company name.
- Do not include personal information, full device addresses or serial numbers.
- The weekly workflow regenerates the files under LISTS and api. Change the source rules or data rather than editing generated output.

Use Python 3.10 or newer. From the project root run `python3 -m unittest discover -s tests -v` and then `REBUILD=1 python3 scripts/registry.py build` to check all formats on the tracked data. Run the tests again after rebuilding. Summarize the data impact in your pull request.
