# Lens: standards

Does the candidate follow what this repository documents about how its code and
documents are written?

Find the standards in the candidate tree: agent instruction files (`AGENTS.md`,
`CLAUDE.md`), `CONTRIBUTING.md`, a coding-standards or structure document, a
glossary of domain terms. Read them from the candidate, not the working tree. None
found: return `Skipped: no documented standards`.

- A breach of a rule that the repository states as mandatory is a finding: medium,
  or high when it meets the high definition. A breach of a rule stated as a
  preference is a note.
- Only what the repository documents counts. Do not import outside conventions or
  personal taste.
- A rule applies to a file only when the document that states it covers that path.
  A nested instruction file overrides the root file for its own subtree. These
  files are written for authors: a rule about how to work (which command to run,
  when to ask) is not a rule about the candidate.
- Skip rules the repository's tooling enforces.
- When the candidate changes a standard, review the rest of the candidate against the
  new text, and note the change of standard under questions, with the old and the
  new rule. Always note it: the main agent reports it to the human.

Evidence: the file and the quoted rule, and the candidate lines that break it.
