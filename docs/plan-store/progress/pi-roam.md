---
summary: Pi Roam plan mode — the harness field on plan-store drafts, the Pi Roam plan-mode skill, and what was observed about Pi Roam's question cards and documents.
read_when:
  - changing the Pi Roam plan-mode skill or the harness field of plan-store drafts
  - adding plan mode for another harness that has no native one
  - checking how a Pi Roam question card reports its answer
---

# Pi Roam plan mode

Predecessor: [OpenClaw plan mode](openclaw.md). The
[skill](../../../harnesses/pi-roam/skills/plan-mode/SKILL.md) owns the
conversation and the human decision. [Plan-store](../../../scripts/plan-store/README.md)
owns the private draft files and the opt-in archive. Classification: Contract ×
Authored. Plan approved 2026-12-31.

Pi Roam has no native plan mode. Plans from every harness stay in one place,
`~/.lightbridge/projects/<key>/plans/`, and each file says which harness wrote
it.

## Milestones

- [x] Harness on every draft (2026-12-31): `draft new` requires `--harness`
  from a closed list (`openclaw`, `pi-roam`), with no default. The value stays
  through revisions and reaches the archive on approval. Both `list` commands
  show it. The OpenClaw skill passes `--harness openclaw`.
- [x] Pi Roam `plan-mode` skill (2026-12-31), under the same name as the
  OpenClaw skill. It shows the plan as a Markdown document beside the
  conversation and asks for the decision on a question card that is sent to
  the requester only.
- [x] Mechanics (2026-12-31, Pi Roam 1.12.0, in the session that wrote the
  skill, on a throwaway project with its own state directory): new, document,
  card, revise, withdrawal of the older card, refusal of the older token, and
  a document edit saved as the next revision.
- [x] A person approved the card of revision 3 in that run (2026-12-31). The
  status update carried the request id of that card; the document equalled the
  saved body; `approve` filed the plan with `harness: pi-roam`,
  `approval: human` and `revision: 3`, and the archive `list` showed `pi-roam`.
- [ ] Acceptance by an agent that did not write the skill, on a real task in a
  new Pi Roam session.

## Not planned

- **A Pi Roam plugin.** It could add a Plan switch to the composer, block
  `write` and `edit` until approval, and hold a tool call until a person
  answers its card. The owner decided against it on 2026-12-31. Without it the
  mode stays a workflow: Pi Roam does not withhold the agent's write tools.

## Deferred

- A `/plan` prompt template as a fixed way into the mode.
- The same plan sections for OpenClaw. Its skill marks decisions inline; the
  Pi Roam skill has a *Decisions for you* section.

## Confirmed contracts

Observed on Pi Roam 1.12.0 on 2026-12-31. Recheck after a Pi Roam upgrade.

- The answer to a question card arrives as a status update with the request id,
  the status and the answer text. It carries **no sender**, and the request
  record does not name who answered. The skill therefore sends the card to the
  requester only and matches the request id of the current revision.
- A withdrawn card reports `closed`, also as a status update. It is not a
  decision.
- A card expires 7 days after it is raised.
- A document made by the agent can be edited by people. The skill compares
  the document with the saved body before it saves a revision, presents a
  resumed plan or approves. On any difference it asks the requester which text
  stands; it does not merge. Pause and discard do not save first.
- A document `edit` whose `old` is the whole text read earlier is refused when
  a person changed that text meanwhile. Text a person added after it stays in
  the document. The skill replaces the document's text this way and reads it
  again afterwards. A plain `write` would replace a person's edit.

Not tested: whether `to` keeps a second person in the session from answering;
a declined card; an expired card.
