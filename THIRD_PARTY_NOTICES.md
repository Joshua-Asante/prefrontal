# Third-party notices

This file lists material in this repository that came from other projects, with the notice
each licence asks for. It keeps its own licence; the repository's MIT [LICENSE](LICENSE) does
not replace it. The kit carries its own copy of the notice for what it ships,
in `kit/THIRD_PARTY_NOTICES.md` from kit 0.1.3.

## fable-method

`.claude/skills/fable-method/SKILL.md`, `.claude/skills/fable-method/references/failure-modes.md`
and the kit's copies of both under `kit/skills/fable-method/` are adapted from [Sahir619/fable-method](https://github.com/Sahir619/fable-method) at commit
`88b5cf36b10ee3679e08ee0f0181b9774d481508`, which is distributed under the MIT License below.

```text
MIT License

Copyright (c) 2026 Sahir619

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## pypa/packaging

`experiments/packaging-perf/candidate/0001-regex-groups-once.patch` is a patch to
`src/packaging/version.py` of [pypa/packaging](https://github.com/pypa/packaging) at commit
`6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc`, and holds lines of that file. So do the four diffs
under `experiments/packaging-perf/selection/`: `regex-groups-once.diff` for the same file, and
`specifier_filter_partial/A.diff`, `B.diff` and `C.diff` for `src/packaging/_ranges.py`.
pypa/packaging is made available under either the Apache License 2.0 or the BSD licence below.

```text
Copyright (c) Donald Stufft and individual contributors.
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

    1. Redistributions of source code must retain the above copyright notice,
       this list of conditions and the following disclaimer.

    2. Redistributions in binary form must reproduce the above copyright
       notice, this list of conditions and the following disclaimer in the
       documentation and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## Calibration task packs

`experiments/calibration-registration/run/counted/packs/` holds parts of
[pypa/packaging](https://github.com/pypa/packaging),
[cpburnz/python-pathspec](https://github.com/cpburnz/python-pathspec),
[tox-dev/platformdirs](https://github.com/tox-dev/platformdirs) and First Passage. The commits,
licences and copyright lines are in
[`pack-licenses/README.md`](experiments/calibration-registration/run/counted/pack-licenses/README.md),
beside copies of the licence texts. The First Passage parts are all rights reserved by Joshua
Asante, and this repository's MIT licence does not cover them.

## Public PyPI data

`experiments/packaging-perf/corpus/` holds data, not code: the project names and download counts
published by [hugovk/top-pypi-packages](https://github.com/hugovk/top-pypi-packages), and version
and requirement strings read from PyPI for those projects. That repository had no licence file
when checked on 2026-12-24. The MIT licence of this repository is not claimed for this data.
