---
name: workflow-map
description: >-
  Recommend which skill or workflow to use next, when to switch, or how to
  choose between similar skills. Use on name or a clear request for workflow
  advice. For a direct request to do the work, use the relevant skill directly.
metadata:
  version: "2026-12-21"
---

# Workflow map

Give advice and stop. Read only what is needed to choose. Never run the
recommended workflow, install anything, write state, activate a mode or
dispatch work as part of a lookup. A caller already doing authorized work
keeps its original scope.

## Find the first open decision

Identify the desired outcome, what is already settled and where the person
wants to stop. Use the conversation and relevant project instructions.
Inspect an available fact before asking about it. If one unknown would
reverse the choice, ask one focused question or give the two conditional
answers. Skip steps the person has already completed.

Read the guide that matches the decision. Follow another only when the
request crosses into it.

| Decision | Guide |
| --- | --- |
| Explore risks, plan, interview or try an experiment | [Framing](references/framing.md) |
| Choose a design lens or prepare to build | [Architecture](references/architecture.md) |
| Diagnose, implement, review, commit or ship | [Delivery](references/delivery.md) |
| Find evidence, analyze data or author a notebook | [Research and analysis](references/research-and-analysis.md) |
| Explain, simulate, collect feedback or teach | [Explanation and learning](references/explanation-and-learning.md) |
| Work with imaging, privacy, logs, documents, media or agent setup | [Specialist workflows](references/specialist-workflows.md) |
| Continue here, hand off, resume or reflect | [Session boundaries](references/session-boundaries.md) |

## Check the candidates

1. Search the active harness and project by name and description. Include
   relevant local or third-party skills even if the guide omits them.
   Explicit-only skills may be hidden from the prompt. Check the specific
   install or picker when accessible. Avoid loading the full catalog.
2. Read each candidate's `SKILL.md` before recommending, comparing or
   skipping it. Prefer the installed copy. For a missing skill, look up
   the guide's public `domain/name` key at `plugins/<domain>/skills/<name>/SKILL.md`
   in a checkout or the [public repository](https://github.com/Lightbridge-KS/agent-stuff).
   Keep private names and project context out of remote lookups.
   If the definition is unreadable, mark it **unverified** and give a lookup
   hint. For each definition read, check the trigger, prerequisites, effects,
   invocation limits and stop rule. Its procedure takes precedence over
   the guide. Respect the project's required checks and the user's limits.
3. Distinguish **available here**, **source only** and **unverified**.
   A checkout or profile alone cannot prove runtime access. For duplicate
   names, check the provider, audience and destination before choosing.
   If the skill or a prerequisite is missing, give a lookup hint or a
   verified alternative that preserves the requirements. Never invent a
   command or bypass a required gate.

## Give the shortest useful answer

- **Start here** with one skill and its verified provider or path. A native
  action or "no skill needed" can be the best answer.
- **Why now** names the fact that decides between the closest choices.
- **Switch when** gives the condition for the next move. For a whole
  workflow, show just the conditional steps and the first human decision.
  For a comparison, give a concrete case on each side.
- **Suggested prompt** asks for the first move directly. Preserve the
  original limits. Qualify ambiguous names. Use plain language if invocation
  syntax is uncertain. For a comparison, give an example request for each
  choice. Avoid sending the person back through the map.

If clarification is essential, ask the question alone and wait.
