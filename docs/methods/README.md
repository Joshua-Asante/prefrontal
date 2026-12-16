# Pinned methods

Prefrontal's Inquiry faculty uses INQHIORI and its Discipline faculty uses The Order
([goals.md](../goals.md#mission-and-structure)). The copies here are pinned byte for byte, so a
contract can name the exact text that governs it. Pinned by Joshua's ruling of 2026-12-13: "Pin
both under docs/methods/, with version, date, source and SHA-256."

| Method | Version and date | File | Source | SHA-256 |
| --- | --- | --- | --- | --- |
| The Order | v7, frozen 2026-12-13 | [the-order-v7-2026-12-13.md](the-order-v7-2026-12-13.md) | Markdown export of the Claude doc [The Order — v7](https://claude.ai/artifact/M5D7qoh5Bqmm34icPDD4pn) | `97e951885373617a70483d2d7d78cdcc568b14ca481840f91a75efe5e5ecd1a2` |
| INQHIORI | General Edition, 2026-12-01 | [inqhiori-general-edition-2026-12-01.html](inqhiori-general-edition-2026-12-01.html) | The published page [INQHIORI](https://claude.ai/artifact/5QksnjuUNpCTDsvGZRTMww), its `index.html` as served | `1a8ca984c4b0dc079ed1a78d4e7eab5c6e188128784d62c12dc93372c7e9af7b` |

Each hash covers the file's bytes as stored by git. The repository checks text files out with
LF line endings (`.gitattributes`), and both files were LF-only when added, so a checkout hashes
the same on every platform: `sha256sum docs/methods/the-order-v7-2026-12-13.md
docs/methods/inqhiori-general-edition-2026-12-01.html`.

## How each copy was checked

- **The Order v7.** Its expected hash was recorded when Joshua froze it on 2026-12-13 (on the
  Notion page "The Order v7 — frozen method", which says the hash covers the exported file). On
  2026-12-14 the doc was exported again as Markdown (4,950 bytes) and hashed: the hash matched,
  so the export was added unchanged. The ruling required this check before import. A local file
  named `The Order.md`, dated 2026-12-12 and headed "v7 draft", hashes differently and is not
  this version.
- **INQHIORI.** No hash was recorded for it before. The page headed "general edition ·
  2026-12-01" was read on 2026-12-14 at artifact version `1796175872-b1d2`. The artifact server
  listed its `index.html` with the hash above, and a local hash of the saved bytes (8,506 bytes)
  gave the same value. It is an HTML page: its fonts load from Google Fonts, and the text is all
  in the file.

## Versions and contracts

- **The Order v4** is kept as historical context. The pilot spec cites it
  ([Pilot acceptance layer.md](../spec/Pilot%20acceptance%20layer.md), sources), and that
  citation stays: existing contracts keep the versions that governed them ("Existing contracts
  retain their governing versions"). v4 is not pinned here.
- A new contract names the version it runs under, from this table.
- The Order says it binds only contracts dated after a change to it. A new version is added here
  as a new file with its own row; a pinned file is never edited.
