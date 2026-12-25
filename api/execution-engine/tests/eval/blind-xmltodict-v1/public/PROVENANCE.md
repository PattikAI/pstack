# Public fixture provenance (blind eval v1)

- Upstream: https://github.com/martinblech/xmltodict
- Release: v0.14.2 (annotated tag 27473507cfd54107b1374dcb01ac9c4fa586bb0a, peeled commit **0952f382c2340bc8b86a5503ba765a35a49cf7c4**, dated 2024-10-15)
- Release tree (commit pinned): https://github.com/martinblech/xmltodict/tree/0952f382c2340bc8b86a5503ba765a35a49cf7c4
- License: MIT (verbatim upstream LICENSE included).
- Latest upstream tests use pytest; select this real earlier stable release because its **original test suite already uses stdlib unittest**, fitting the frozen candidate interface. No conversion or new tests added to the upstream fixture.
- Exact files copied byte-for-byte to one root fixture, flattening only the directory path of the shipped parser unittest module. These are not synthetic sources/test cases:
  - [target xmltodict.py](https://github.com/martinblech/xmltodict/blob/0952f382c2340bc8b86a5503ba765a35a49cf7c4/xmltodict.py) — Git blob 098f62762aede2b6eb11d2b7c11c62cf71af81f6; SHA256 2643a5fc627073c3beea30eee2c63834922b1cbf5759d1e878e415e92c4cee93 (18,480 bytes).
  - [original tests/test_xmltodict.py](https://github.com/martinblech/xmltodict/blob/0952f382c2340bc8b86a5503ba765a35a49cf7c4/tests/test_xmltodict.py) — Git blob 7dd22b53f3b092727e4a86017b843c7151ded605; SHA256 dd02fa4a078d0454cfaf7226485579152dd486c8e866b9957641ce058e4a4096 (14,651 bytes); fixture filename test_xmltodict.py.
  - The upstream README and LICENSE are retained separately.
- Upstream isolated baseline, CPython 3.12.16, fresh detached checkout, no code changes: `python3 -B -m unittest tests.test_xmltodict` (34 tests, all expected outcomes); `python3 -B -m unittest discover -s tests` (60 tests, all expected outcomes).
- This evaluation's **bounded subject** is the 34 upstream parser tests, not all framework/package behavior. No claim for the unparse test module, unsupported repository layouts or general-purpose test discovery. Independent reference testing separately uses the full shipped suite where available.
- Candidate pinned: Pstack git commit `6d53d51506da01be94ce7a55568f3a072a308df0`.
