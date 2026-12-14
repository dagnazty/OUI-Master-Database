# Registry formats

[Open the web app](https://dagnazty.dev/oui/) · [Download the data](https://dagnazty.dev/oui/#downloads) · [API documentation](../README.md#static-api)

The first-byte API is retained for older clients. Read [its index](../api/index.json) for the actual file names and uncompressed sizes. The historic examples in this directory assume 24-bit keys and may not fit large partitions in memory. They do not implement the v3 website’s prefix handling.

For smaller downloads, the [version 3 manifest](../api/v3/pages.json) describes each JSON file with a size ceiling of 49,152 bytes before parsing. JSON objects are keyed by uppercase hex prefix without separators. Each value holds the registered name, registry and country in that order. A missing country is null.

The [release manifest](../api/v3/index.json) records the date, snapshot hashes, previous revisions, counts and catalog field order. Use one release consistently. Verify its file hashes before replacing a local copy.

Source names describe public organization registrations. Device type, model, owner and current location cannot be established from this dataset.
