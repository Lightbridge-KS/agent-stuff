# Which design question is open?

## A whole system

- **Discover the boundaries together.** `coding/c4-architect` elicits actors,
  system scope and containers through dialogue. Use it when those choices
  still need the person's input.
- **Produce the system document.** `coding/system-architecture` explains
  existing code or compiles known requirements into a design. Both skills
  can produce C4 diagrams. The need for an interview decides between them.
- **Prepare to build.** Once the designs and framework are settled,
  `coding/codebase-blueprint` reconciles their claims against the framework
  docs before proposing an object model. If the designs still disagree
  about a product choice, expose that decision first.

## A narrower question

Choose the question the person wants answered. The other lenses can wait.

| Question | Starting point |
| --- | --- |
| What do we store and how does it move? | `coding/data-architecture` |
| Where does trust change and what protects the crossing? | `coding/security-architecture` |
| Which tests, seams and gates prove a claim? | `coding/testability-architecture` |
| What can change after release through settings, hooks or plugins? | `coding/extensibility-architecture` |
| What do people and developers see or call? | `coding/surface-architecture` |
| Which visual tokens belong in DESIGN.md? | `coding/design-md` |
| How can a person point to a web screen region in code? | `experiment/ui-labels` |

For one module, `coding/codebase-design` asks what the interface can hide.
Use `coding/balanced-coupling` when a change spreads across modules and
`coding/clean-architecture` when the question is dependency direction or
how much layering the project needs.

## An agent

For the loop, memory and tools, use `coding/agentic-architecture`. To
choose how much of the harness to build or own, use `coding/harness-design`.
For a CLI or API the agent **drives**, use `coding/ax-interface`. For UI
the agent **produces**, use `experiment/generative-ui`.
