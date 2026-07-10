# Prelaunch Gate 2026-07-10

Status: not launched.

Prepared is not promoted. The Show HN post stays staged until these checks are
complete:

1. `https://github.com/mumpix/wydcode` is public.
2. The BUSL-1.1 license, including its Additional Use Grant and Change Date, is
   present in the public repository.
3. Every npm metadata link resolves publicly.
4. Public docs and generated-receipt indexes explain the `wydcode` public name
   and the historical Socra Harness engine labels.
5. README links directly to the append-only receipts.
6. Two developers who have never seen the project complete the full
   `fix -> review -> approve -> promote -> test` loop using only the public
   README and no coaching.
7. Every stall is recorded verbatim, fixed in docs, and rerun with a fresh
   tester when required.

Metadata remediation in progress:

- `wydcode@0.3.3` advertises:
  - `repository.url = git+https://github.com/mumpix/wydcode.git`
  - `bugs.url = https://github.com/mumpix/wydcode/issues`
  - `homepage = https://mumpixdb.com/wydcode`
- The repository and issue URLs now resolve publicly.
- The old homepage returned HTTP 500 and is not a durable product endpoint.
- `wydcode@0.3.4` changes `homepage` to the public GitHub repository. This item
  remains open until the registry metadata and tarball are verified after publish.

All metadata links must resolve publicly before the stranger test.
