# Calibration examples

Borderline cases for the [finding threshold](reviewer-contract.md#finding-threshold).
Each one names the test that decides it.

**Finding**

- A documented fresh install needs a file that the candidate neither ships nor
  creates in setup. Reachability: the install command in the README, on a supported
  platform. Cite the command, the missing file, and the platform.
- A retry after a lost response builds a new transaction key, so one request can
  charge twice. Sibling search: check the other changed retry paths for the same
  mechanism and list each one.
- A new instruction in a skill file contradicts a rule that `AGENTS.md` states as
  mandatory. Quote both lines and show that the rule covers that file.

**Not a finding**

- A tool that the repository declares as Linux-only fails on Windows. Reachability
  fails: no supported environment meets it.
- The changed function mishandles an empty list, and its only caller rejects an
  empty list first. Reachability fails. If a second supported caller skips that
  guard, trace that path and report it.
- A function has no test. The do-not-report list covers it: a request for more
  tests with no failing path named.
- The base has the same wrong default, and the change does not touch it. Causality
  fails.

**Question**

- A migration may drop existing values, and the result depends on the engine
  version, which the candidate does not pin. Name the missing fact and a focused
  check on disposable data.

**Note**

- A troubleshooting guide that works links to a chapter, where a link to the
  recovery command would save the reader a search. Consequence fails; the item is
  true and costs one line.
- The CLI prints `p95.0` where the report script prints `p95`. Nothing parses
  either output.
