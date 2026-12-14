# Organization directory

OUI Atlas is a fork of [Ringmast4r’s OUI Master Database](https://github.com/Ringmast4r/OUI-Master-Database). Its [organization reference](https://github.com/Ringmast4r/OUI-Master-Database/blob/7719629f0ca91c403eb3b9afcb33b8cb2d63f830/data/organizations.json) credits hardware-devices.db. The compressed reference includes the exact names and category data at that revision. The original artwork is excluded.

The pinned data can be reproduced with `python3 scripts/pin_organizations.py`. Its source SHA-256 is `10b107a35dba112cffade6907464aa205d939858d0bcc14c61a15f03fcfd8d65`. Updating it requires review of the new revision, its digest and the resulting organization changes.

Atlas preserves the original registered name and groups entries by exact reference match first. A punctuation-only fallback applies when a spelling has a unique match. The grouping is for navigation. It does not establish legal ownership or a corporate succession.

The [reviewed list](reviewed.csv) records source links, review dates and editorial categories for selected companies. These take priority over the pinned reference. High confidence indicates direct product evidence. Medium indicates broader portfolio evidence. Imported confidence uses the original score, with high starting at 0.90 and medium at 0.70. The underlying score and source are preserved. These labels refer to an organization's catalog, never a particular device. Unknown or conflicting names receive no inferred classification.

Copyright © Ringmast4r. The original project describes its license as MIT. The notice below accompanies the retained material. Upstream registry and historical sources retain their respective terms.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
