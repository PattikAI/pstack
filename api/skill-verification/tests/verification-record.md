# Slice 1 — observed verification, 2026-12-24

Scope: the local native implementation of the submitted-evidence consistency
checker. Not an application mutation campaign, proof of the XML rules, or
repository-wide verdict. Tests were written independently of the implementation.

- Blood 0.0.22 (#22a8a91f); Debian Clang 19.1.7 (3+b1); Linux x86-64.
- Canonical XML and regenerated Claude Code skill XML SHA-256:
  `fe06d46ed2d711ec1ebe0f969310a5a71fb320a833328be17a8b64b7ace222fe`.
- Native executable SHA-256 in this build:
  `dd612afd35ac003ebf8b785fbed7f17a335099e9da06eb1d1b23c7b9c3423cc2`.
  This identifies the tested binary, not a reproducibility guarantee.
- Three Blood VM tests completed with expected results; `blood check` completed.
  `blood lint` reported one upstream `xml.Token` large-copy-struct advisory.
- 38 black-box test methods completed with expected results independently,
  including invalid and unresolved input cases. In the initial expanded suite,
  a test expecting unresolved evidence also submitted a contradictory mutant
  completion count; the independent reviewer separated the two scenarios and
  tested both rather than relaxing their expected results.
- Harness generator's byte comparison reported the generated tree up to date.
- Two reviewers identified gaps, including duplicate mutant digests,
  baseline/restoration completion counts, conflicting dispositions, exit-code
  domain, and the distinction between declared and observed test evidence.
  Findings led to explicit checks and limitations. Unicode visibility remains
  unestablished.

## Deliberately weakened adjudicator experiments

`python3 tests/probe_adjudicator.py /absolute/path/to/skill_verification`

The unmodified executable completed the full 38-method suite before and
after the experiment. Original `adjudication.blood` SHA-256 before and after:
`624d7168192658eac014a43569b8cacd9f6672cc8282adce080aec652868adee`.
Each variant was made by replacing exactly one source site in an isolated
temporary copy, building an executable, and invoking the named independent
black-box test. All three builds exited 0; each named method produced an
assertion failure, not a compilation or harness error.

| Removed check | Variant source SHA-256 | Named discriminator observed |
| --- | --- | --- |
| Duplicate mutant ID | `787d648389273db9480a3a4e6238c22249d197393c648942c8fea99e1c11240f` | `test_duplicate_mutant_id` |
| Successful mutant build for a claimed kill | `4ef10dd897893792f71862e3acc2d8da57167312f5fa32011408fdcf7f06391f` | `test_failed_or_unknown_build_cannot_support_kill` (two subcases) |
| Restoration source digest identity | `606711e961a5900ada52a90c5ee43026555a0878e30aec08624b5b39e2b89bd9` | `test_restoration_source_command_and_test_identity_must_match` (source digest subcase) |

These are three selected discriminators, not an exhaustive mutation analysis.
They show that those specific checks are exercised by the independent tests.
The synthetic application evidence fixture still declares no observed
execution and no interpreted transcript. Actual campaign execution is the
next unimplemented boundary.
