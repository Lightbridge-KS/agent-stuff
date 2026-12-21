# From a change to delivery

Find the requested stopping point. Include only actions inside it in the prompt.

- **Understand a failure.** If the cause is unknown, recommend reproducing
  the symptom first. If a cheap local test can expose the bug, suggest a
  failing regression test before a fix. Check for a project test workflow.
- **Leave a local diff.** Recommend implementation and the relevant checks.
  Apply `coding/reproducible-codebase` to maintained code and
  `coding/write-for-the-clone` to durable repo docs. These apply during the
  work. For a requested human-facing prose edit, use `writing/unslop`.
- **Review only.** `coding/change-review` inspects a staged candidate,
  branch or PR. Specify the base and candidate when known. Standalone review
  preserves files, staging and branch tips. Check reviewer availability.
- **Commit locally.** Keep the required review for maintained work. Check for
  a local commit workflow. A push or PR exceeds this request.
- **Open or update a draft PR.** `coding/pr` owns the checks, required
  review, commit and push. Avoid scheduling the same review twice. A paused
  review blocks the commit.
- **Check status.** A one-time CI lookup needs no shipping workflow. Only
  recommend watching, fixing or merging when the request covers it.
- **Clean up after merge.** `coding/switch-pull-prune` verifies the merge
  before pruning. A dirty tree stops cleanup.

`coding/yolo-ship` is an explicit human opt-in for low-risk work through
merge and cleanup. Discuss it when asked. Never select it from "ship this",
a green check or a prior turn. A comparison or quoted trigger grants no
authority to run it.
