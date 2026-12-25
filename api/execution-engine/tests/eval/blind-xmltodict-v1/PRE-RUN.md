# Blind evaluation checkpoint (pre-execution)

Candidate source commit: `6d53d51506da01be94ce7a55568f3a072a308df0`.
Unchanged native execution tool and adjudicator rebuilt; see
[candidate receipt](candidate-receipt.txt).

- [Public evaluation task](public/TASK.md).
- [Real upstream provenance](public/PROVENANCE.md), including unmodified
  MIT-licensed source and test files.
- Public manifest SHA-256:
  `686db0d4486e36f4287af0826684a1f5d78406c9c2387caab481b406a3ed50be`.
- Withheld designer manifest SHA-256:
  `de84513ef9e02e7a199d07b26a66897a8c6a52105335f67456de1c67963c1660`.
- [Independent pre-run audit](public/AUDIT_GATE.md), SHA-256:
  `61552886275fb64087ea7e17a9779b6adb0395aabb315892e4d6a4eac1eecef3`.

The gate concerns validity of the evaluation design, not success of Pstack.
No private oracle inputs or labels are published here. A third agent receives
the public task and unchanged candidate only, freezes its actual evidence
before the independent auditor compares it against the reference, and does
not modify the candidate. This checkpoint is committed before that execution.

The designer and auditor independently confirmed the private archive was
sealed before the blind execution role started. The authenticated encrypted
archive SHA-256 is
`f40d889b6ea8bfe6ac982b1ffe92d90446e4bfcdc1d8691cd9a605afaffec9d0`;
the private auditor manifest SHA-256 is
`6e46c57031e72f7cf8647a5ab6b221bfc999803a01cc6f8812f6657aa5a22c2a`.
The decryption credential remains only with the reference reviewers, and their
generated plaintext copies were removed. The execution agent receives a
fresh context, no decryption key, and only the public task and pinned
candidate. This is a role-separated holdout, not an OS-enforced sandbox.
