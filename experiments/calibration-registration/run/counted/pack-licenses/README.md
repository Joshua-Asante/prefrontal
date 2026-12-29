# Sources and licences of the eight task packs

[`../packs/`](../packs/) holds the eight counted task packs of goal 2, byte for byte as they were
admitted. Every file in a pack is covered by the manifest in [`../reveal.json`](../reveal.json), so
notices are kept here, beside the packs, and nothing is added inside them.

Each pack holds part of another project: some files from before a historical fix (`parent/`), the
fix as a patch (`seeded/reference.patch`), and tests taken from or based on that project's tests.
Those parts keep the licence of the project they came from. This repository's MIT
[LICENSE](../../../../../LICENSE) does not replace it.

| Task | Project | Parent commit | Fix commit and pull request | Licence | Copyright line |
|---|---|---|---|---|---|
| g2-01 | [pypa/packaging](https://github.com/pypa/packaging) | `8e21512a575ff7cab33e15f77d5f67f278271f07` | `8efde605cc2666f4ab75e028b578b395ba288401`, [PR 1519](https://github.com/pypa/packaging/pull/1519) | Apache-2.0 or BSD-2-Clause: [LICENSE](g2-01/LICENSE), [LICENSE.APACHE](g2-01/LICENSE.APACHE), [LICENSE.BSD](g2-01/LICENSE.BSD) | Copyright (c) Donald Stufft and individual contributors. |
| g2-02 | [Joshua-Asante/first-passage](https://github.com/Joshua-Asante/first-passage) | `b3d3e6339bfb75e3d93917b6bb0f4826c7fc58ab` | `9007a638ee7dd11f7aa4e6592825222317f81173`, [PR 1162](https://github.com/Joshua-Asante/first-passage/pull/1162) | All rights reserved, see below | Copyright (c) 2026 Joshua Asante. All rights reserved. |
| g2-03 | [Joshua-Asante/prefrontal](https://github.com/Joshua-Asante/prefrontal) (this repository) | `65663c0e92bcb9d05b85d081e7cbca607ff1ebd2` | `d79ba4e3e21ba7fbb472a675660fc0394f456e11` and `854578c05d6fbd4e877def0f786c5996991a9b72`, [PR 19](https://github.com/Joshua-Asante/prefrontal/pull/19) | MIT: this repository's [LICENSE](../../../../../LICENSE) | Copyright (c) 2026 Josh Asante |
| g2-04 | [Joshua-Asante/first-passage](https://github.com/Joshua-Asante/first-passage) | `20e48e696f93ffe4f966be206c18c30842ba3319` | `7ca9074320d10ebb03805bd86d8a938d99a2ab55`, [PR 1047](https://github.com/Joshua-Asante/first-passage/pull/1047) | All rights reserved, see below | Copyright (c) 2026 Joshua Asante. All rights reserved. |
| g2-05 | [cpburnz/python-pathspec](https://github.com/cpburnz/python-pathspec) | `9709fdc9c2c7de9e033b6123bbf39579a816dfe6` | `4a04d44b2ac24273d1e536414ab3828092ac384d`, [PR 173](https://github.com/cpburnz/python-pathspec/pull/173) | MPL-2.0 for code before 2026-05-24, MIT or MPL-2.0 for later code: [LICENSING.md](g2-05/LICENSING.md), [LICENSE-MPL-2.0](g2-05/LICENSE-MPL-2.0), [LICENSE-MIT](g2-05/LICENSE-MIT) | Copyright 2013-2026 Caleb P. Burns |
| g2-06 | [Joshua-Asante/first-passage](https://github.com/Joshua-Asante/first-passage) | `4050f6da949068fc85e6862f9976c41d7079e46b` | `f2c4ae37e3db34d7ae803fdad9b9435aa244a337`, [PR 1098](https://github.com/Joshua-Asante/first-passage/pull/1098) | All rights reserved, see below | Copyright (c) 2026 Joshua Asante. All rights reserved. |
| g2-07 | [tox-dev/platformdirs](https://github.com/tox-dev/platformdirs) | `5ea9d0d3755eba431d2251ad67fa522048d6185e` | `b3dd4daf564aaa46fc0219fffc8f88268f657c46`, [PR 733](https://github.com/tox-dev/platformdirs/pull/733) | MIT: [LICENSE](g2-07/LICENSE) | Copyright (c) 2010-202x The platformdirs developers |
| g2-08 | [Joshua-Asante/first-passage](https://github.com/Joshua-Asante/first-passage) | `e7ebfbec020370a005b9fe4f51dda83a194a5c47` | `caf1f961904ce2c65f3cdbb997ad86426b77c83f`, [PR 1160](https://github.com/Joshua-Asante/first-passage/pull/1160) | All rights reserved, see below | Copyright (c) 2026 Joshua Asante. All rights reserved. |

The licence files here are copied from each project at the parent commit.

## First Passage code (g2-02, g2-04, g2-06, g2-08)

These four packs hold First Passage code. All rights are reserved by Joshua Asante. It is included
here by his decision of 2026-12-28 and is **not** covered by this repository's MIT licence: no
permission to copy, modify or distribute it is given by its presence here.

## What was changed or written for the experiment

- The `seeded/plausible_wrong.patch` and `seeded/reject_all.patch` files were written for this
  experiment. They are deliberately wrong and did not come from the projects.
- `parent/` holds only the files a task needs, not the whole project. The files are unchanged,
  except in g2-07: `tests/test_api.py` and `tests/conftest.py` are cut down from the originals, and
  `src/platformdirs/version.py` is a placeholder for a file the project's build generates.
- `registered_new_test.py` is taken or adapted from the project's tests. Each `package.json` says
  how, under `registered_test_provenance`.
