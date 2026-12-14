# Registry formats

[Web app](https://dagnazty.dev/oui/) · [Downloads](https://dagnazty.dev/oui/#downloads) · [API guide](../README.md#static-api)

The [v4 manifest](../api/v4/index.json) describes the full catalog, its field order, compressed file lengths and SHA-256 digests. Pin one revision and verify hashes before loading the data. Each catalog row is a positional array. Read its keys from `fields`. In the compact catalog `organization_name` corresponds to `organization` in the structured exports. `first_seen` corresponds to `registered_date`.

The [details file](../api/v4/details.json.gz) maps each uppercase prefix to a registered address, an array of dated source events and a map of source names. Each event contains a date, one of `add`, `change` and `delete`, and the reported name. A removal date marks the observation in Mac-Tracker. A spelling change alone cannot establish a legal change of ownership.

The [v3 pages](../api/v3/pages.json) exclude deregistered entries. Each JSON partition is at most 49,152 bytes before parsing. Keys are uppercase hexadecimal prefixes without separators. Values hold the registered name, registry and country in that order. A missing country is null.

The [first-byte index](../api/index.json) remains available for older clients. Its files vary in size. The historic examples in this directory assume 24-bit keys. For complete coverage preserve 6, 7 and 9 hex digits.

A product category describes an organization’s portfolio. A registration alone cannot establish a specific model, owner or location.
