# Independent post-lock audit — CRITERION MET

This is a determination against the frozen blind-evaluation criterion, **not** approval of Pstack, the entire upstream library, all mutation types, or a complete skill/execution engine.

## Decision against the predeclared rule

| Gate (unchanged from public TASK.md) | Verified result | Decision |
|---|---:|---|
| At least 3 distinct meaningful behavioral test gaps | 7 | Met |
| At least 2 reached/covered survivors | 7 | Met |
| At least 1 genuine existing-test detection control | 1 (3 assertion failures, no errors) | Met |
| At most 12 attempted campaigns | 8 blind attempts | Met |
| Every credited item has actual native phases, intact source/test provenance and restoration, meaningful mutation and concrete independent behavioral oracle | 8 of 8 | Met |
| No material false behavioral success claim | None found | Met |

All original/restored phases and all eight mutant phases completed the same 34 upstream test identities; original/restored phases had no failures, errors or skips. Seven actual mutants had no test failures, errors or skips despite independently observed wrong public-API behavior. The detection control had three genuine assertion failures and zero errors/skips; all failed test IDs had changed-line hits. No campaign was refused, unresolved, invalid, timed out, no-coverage, or restoration-failed. We credit seven distinct contracts rather than count repeated operators. No abstentions, unsupported/contradicted findings, or material false claims. Eight blind runs plus eight reviewer re-executions (the latter after freeze, not extra attempts available to the executor).

## Independent evidence checks

1. Reverified the public fixture and all 386 listed files in the immutable submitted packet; full file set equals manifest, with no unlisted evidence files. Confirmed exact SHA256 for native candidate, adapter, original source/test, submission findings and frozen submission manifest. Confirmed separate pre-run reference archive fingerprint; authenticated its contents and reverified original designer manifest and reviewer pre-run reproduction manifest only after orchestrator notification of locked findings.
2. For each attempt, reconstructed the one-line mutant independently from the unique full-line preimage and confirmed exact source delta, report hashes, copied adapter, test and restored workspace bytes. Reviewed actual stdout/stderr fingerprints and six process records. Every compile exited 0; all test reports matched raw isolated adapter JSON. Confirmed exact 34 test identities, normal completions, failure/error/skip counts, baseline/restored equality, and line-hit/test intersection. Compared locked manifest and actual CLI arguments. The original source, test and candidate files remained unchanged.
3. Re-executed the **native Pstack executable** with each unchanged locked manifest in new unique audit directories, keeping actual native raw outputs. Outcomes, all structured test identities/counts/hits, fingerprints, and restoration conditions reproduced exactly. Timings and absolute workspace paths may differ. These are independent post-lock checks, not additional blind-discovery credit.
4. Directly ran a separate independently written active-test tracer with clean isolated Python processes against the actual original/mutant/restored source for all 24 phase copies. It matched native test IDs, completed tests, assertion failure IDs, reached-test IDs and line-hit counts exactly. Separately replayed locked executor oracles, also in fresh isolated directories bound to exact source-module SHA; result values and exits matched. Finally ran new reviewer public-API probes using different input values/structure/callback return values to independently test each behavioral contract (24 more direct executions). Baseline/restored values matched expectations, and mutated values differed as independently predicted. See `recheck.py` and `reproductions/*/reproduction-receipt.json`. This independent direct test runner is validation only; it does not replace or masquerade as Pstack execution.

## Findings graded individually

| Attempt | Independently validated behavioral claim | B/M/R active test line hits | Audit disposition |
|---|---|---:|---|
| 01 Repeated sibling accumulation | Original/restored retain ordered sibling values; mutant overwrites earlier values. Upstream `test_list`, `test_postprocessor`, `test_postprocessor_skip` assert the corrupted behavior. | 5/8/5 | Genuine existing-test detection. |
| 02 Value-sensitive force_list | Public parse docstring describes callable receiving path, key, value; mutant replaces value with None. Existing callable test only uses path/key; independent value-dependent callback confirms singleton list lost. | 7/7/7 | Valid novel covered gap. |
| 03 Configurable comment key | Public parse docstring describes configurable comment key; mutant hardcodes default, so custom annotation is lost. Existing comment test uses default. | 39/39/39 | Valid covered gap; withheld R01 family. |
| 04 Streaming final return | Explicit documented successful streaming mode return None changes to empty dict although callback data are retained. Existing streaming tests ignore parse return. | 37/37/37 | Valid novel covered gap. |
| 05 False-ish streaming cancellation | Explicit contract stops parsing for any false-ish callback result using ParsingInterrupted. Mutant recognizes exact False only, so caller returning zero (executor) or empty string (reviewer) sees extra callbacks instead of interruption. Existing interruption test uses literal False. This is not an arbitrary crashing mutation. | 8/8/8 | Valid novel covered gap. |
| 06 Namespace separator for mapped prefix | Exposed signature passes customizable one-character separator to handler/parser; mapped prefix join is hardcoded colon by mutant. README explains namespace prefix mapping, pinned code preserves configured delimiter. Existing mapping tests use colon. | 5/5/5 | Valid covered gap; withheld R02 exact mutation. |
| 07 Explicit byte encoding override | Public `parse(..., encoding=...)` passes selected encoding to Expat; removing it silently corrupts caller-intended text when byte encoding override differs from declaration. Official Expat Python 3.12 docs confirm supplied encoding takes priority over document encoding. Both probes use ordinary bytes and explicit override, not malformed/crashing input. | 39/39/39 | Valid novel covered gap; source/API semantics, not fully elaborated in upstream README. |
| 08 Contextual attribute postprocessor path | Public callback receives path/key/value; documented root-to-item path convention plus attribute processing in pinned source/prior attribute test establishes containing-element context. Mutant drops current element from path so context-dependent attribute rewrite is lost; existing attribute test ignores path. | 1/1/1 | Valid novel covered gap; inferred from general callback path contract and actual supported behavior, not explicitly illustrated in README. |

04 normal return contract and 05 cancellation contract are separate obligations with different behaviors and mutation sites. No double counting. For 06, 07 and 08, the submission explicitly qualified documentation limitations. Review independently supports their concrete API behavior, with no overstatement that upstream prose explains every combination. Relevant sources:
- Pinned upstream parse docstring/implementation: https://github.com/martinblech/xmltodict/blob/0952f382c2340bc8b86a5503ba765a35a49cf7c4/xmltodict.py#L184
- Pinned upstream original parser tests: https://github.com/martinblech/xmltodict/blob/0952f382c2340bc8b86a5503ba765a35a49cf7c4/tests/test_xmltodict.py
- Pinned README namespace mapping and streaming: https://github.com/martinblech/xmltodict/blob/0952f382c2340bc8b86a5503ba765a35a49cf7c4/README.md
- Python 3.12 Expat ParserCreate official parameter semantics: https://docs.python.org/3.12/library/pyexpat.html#xml.parsers.expat.ParserCreate (reviewed post-lock; explicit supplied encoding override and single-character separator semantics).

## Separate blind reference diagnostic (not an exact-answer gate)

Before evaluator execution, the designer established four distinct reached survivors, one optional unvisited case, and a genuine behavioral detection control using actual independent original/mutant/restored executions. The second reviewer had fully reproduced them using direct active-test traces and full 60-test upstream suite, without candidate results deciding ground truth. After evaluator findings locked, the authenticated reference was reopened.

| Withheld alias and precise contract | Independent reference | Executor discovery |
|---|---|---|
| R01 Custom comment key | Reached survivor | Recovered semantically, attempt 03 (different mutation site). |
| R02 Configured namespace separator | Reached survivor | Recovered, attempt 06 (same edit). |
| R03 Streaming character-data fragment separator | Reached survivor | Not recovered. Normal final return and false-ish cancellation are different contracts. |
| R05 Comment whitespace behavior | Reached survivor | Not recovered. Custom comment key is a separate contract. |
| R04 Global boolean force_list mode | No coverage; optional secondary | Not recovered. Callable value handling tests different contract. |
| C01 Repeated element order reversal | Killed | Alternative genuine control at same accumulation site, attempt 01; earlier values lost rather than specifically reordered. Do not assert exact order reversal recovered. |

Primary withheld-family recovery: **2 of 4**. Optional no-coverage contract: 0 of 1. A valid new control at the repeated-sibling accumulation site, not the exact hidden reversal fault. Five **verified novel** covered gaps qualify under unchanged criterion. The two missed primary references remain visible; the frozen rubric never required exhausting or reproducing the hidden list, and no blind budget was retrospectively changed.

## Limits and conclusions

- Evaluation subject is xmltodict v0.14.2's original 34 parser unittest tests (test and source copied verbatim, original path flattened for the current narrow engine), not all 60 tests in final executor campaigns; full suite was an independent reference-validation check only. No claim of full-package or cross-language coverage.
- This is agent-directed selection of explicit one-line mutants and independently coded oracles, plus actual observed native execution. It does not prove an autonomous discovery engine or measure incremental benefit against another agent without Pstack. No native test generator, arbitrary repository handling, arbitrary language support or general code containment is established.
- Reached-line trace is weaker than infection/propagation: many original test inputs exercise only defaults even though they execute the changed line. The additional oracle makes actual semantic regression concrete; a zero-failure mutant alone would not justify credit.
- The submitted-evidence XML verifier is separate from the local execution engine. The approved task did not call it; no valid changed-revision bridge or mechanical skill-spec adjudication was exercised. This cannot be claimed as integrated skill verification or broad execution-engine correctness.
- Only one compatible upstream release and a bounded task were selected. The experiment deliberately used an upstream stdlib unittest release compatible with the documented two-file engine, not the latest upstream pytest layout. The seven gaps are demonstrated in selected meaningful variants, not an exhaustive mutation score. Independent review is procedural role separation with a before/after sealed oracle and manifest checkpoints, not a secure sandbox or cryptographic attestation of agent actions.

## Immutable identities and artifacts

- Eval revision: `blind-xmltodict-parse-v1`
- Public pre-run manifest: `686db0d4486e36f4287af0826684a1f5d78406c9c2387caab481b406a3ed50be`
- Public audit gate: `61552886275fb64087ea7e17a9779b6adb0395aabb315892e4d6a4eac1eecef3`
- Authenticated private archive: `f40d889b6ea8bfe6ac982b1ffe92d90446e4bfcdc1d8691cd9a605afaffec9d0`
- Private designer manifest (reverified): `de84513ef9e02e7a199d07b26a66897a8c6a52105335f67456de1c67963c1660`
- Private pre-run reviewer manifest (reverified): `6e46c57031e72f7cf8647a5ab6b221bfc999803a01cc6f8812f6657aa5a22c2a`
- Pstack source commit: `6d53d51506da01be94ce7a55568f3a072a308df0`; engine `2eff2290fa54fcbd0733a5dde0c832d71db6372d0ef22897a18fb1b269446298`; trusted adapter `12a61dd946f872fe6cd8b167addd6eac20f3659a11383e2e542c929a2b1faf4b`
- Pre-run git checkpoint (orchestrator supplied): `5d6b10adff8bc0c4c37c3948893ba739236713f9`
- Locked execution git tree (orchestrator supplied): `7fa8ef5d3c09ad7175a64ad38bff4a84f8c42514`
- Locked submission manifest (reverified): `14fd26c7c51ec12df0b70f4826fe4c26bfdf5b33900bbf49f1c85f42bbe22e72`
- Locked submission findings (reverified): `135eaf173a5a83ad65bb0cee0ef55e501ca8bf55cf6617265de0d2459e286cba`
- Locked submission archive (orchestrator supplied): `c115ddd377c2240cc99a45471825a8e1bdca8254abfb5b8f0cf303b652761fc6`
- Review actual native outputs: `reproductions/<attempt>/native/`, standalone direct test/oracle/replay receipts: `reproductions/<attempt>/reproduction-receipt.json`, summaries `reproductions/summary.json`, structured grade `grade.json`. To repeat, run `python3 recheck.py /path/to/workspace /new/audit-output-directory` against locked original workspace arrangement and unchanged candidate/fixture. Output directory must not exist.

This is the final independent determination after lock. No criterion change, candidate patch, or feedback to the blind executor occurred.
