# Submitted-evidence contract: independent CLI exercises

These test files invoke a compiled CLI using Python's standard library. They do not import verifier logic, consult its internal representation, or execute a mutation campaign. The fixture is entirely **synthetic submitted evidence**. Its source digests correspond to small example function strings; the revision identifiers and execution records are illustrative, not observed Git revisions or executions. A consistent fixture is not proof of an actual test result.

From the package directory:

```sh
python3 tests/test_cli.py /absolute/path/to/compiled/skill_verification
python3 tests/test_cli.py /absolute/path/to/compiled/skill_verification --case test_missing_mutation_delta
```

The default XML path is the canonical skill specification. `--spec` can select another copy of those exact reviewed bytes. Expected rule IDs are derived separately from the XML with Python's standard-library XML parser; the subset marked partial is an explicit bounded contract. Every exercise uses a fresh temporary directory and checks exit code, structured output, execution-observed and transcript-interpreted status and (on adjudication) exact report keys. The report binds the exact submitted evidence bytes with an independently recomputed SHA-256 digest, not just a reconstructed JSON representation. The report contains no score, verified-coverage claim or campaign-success claim. Nonempty output strings are uninspected submitted witness records; they are not independently verified or interpreted. Mutation outcome counts are independently accumulated from submitted records rather than compared to a supplied summary.

## Sensitivity candidates

For a separate, deliberately broken **temporary** source variant, rebuild the CLI and check that the corresponding named test fails. Never alter the original source or count compilation/refusal as evidence of discrimination; the mutated executable must actually run. Restore the original source after experiments.

| Deliberate incorrect change | Expected discriminator |
|---|---|
| Suppress the canary/delta check | `test_missing_mutation_delta`, `test_unchanged_mutant_source` |
| Ignore duplicate mutant IDs or source digests | `test_duplicate_mutant_id`, `test_duplicate_mutant_source_digest_under_different_id` |
| Accept unsuccessful compilation as a kill | `test_failed_or_unknown_build_cannot_support_kill` |
| Ignore test completion when classifying a kill | `test_fake_kill_without_completed_tests_or_assertion_failure` |
| Ignore restoration source/command mismatch | `test_restoration_source_command_and_test_identity_must_match` |
| Convert a timeout or no-coverage to a behavioral detection | `test_timeout_no_coverage_and_invalid_stay_distinct` |
| Accept a survivor's rationale as dispositive | `test_survivor_without_disposition_is_rejected_and_with_disposition_unresolved` |
| Accept an equivalent-mutant rationale as proof | `test_equivalence_argument_is_required_but_is_not_proof` |
| Claim the verifier observed submitted execution | `test_submitted_fixture_is_consistent_not_observed_execution` |
| Drop the reviewed XML digest pin | `test_canonical_xml_byte_pin` |
| Replace the raw evidence digest with a normalized JSON digest | `test_evidence_hash_binds_raw_bytes_not_reencoded_json` |
| Allow completed mutant test counts beyond the baseline | `test_mutant_cannot_report_more_completed_tests_than_baseline` |
| Accept incomplete non-detections | `test_completed_non_detections_require_exact_baseline_count` |
| Accept nonportable exit codes | `test_nonportable_exit_code_rejected_in_every_record_kind` |
| Accept a killed record with a disposition | `test_killed_record_must_not_carry_disposition` |
| Accept embedded NUL or ASCII control-only witness fields | `test_nonblank_evidence_fields_reject_nul_and_control_only_text`, `test_nonblank_baseline_and_restoration_witness_required` |

The harness intentionally avoids asserting that well-shaped fields describe real-world events. The negative cases test semantic consistency within the bounded submitted-evidence contract only. Text guards exercise embedded NUL and ASCII control-only strings; Unicode grapheme significance and normalization are not established by these exercises.
