# Lens: reproducibility

Can durable work in the candidate be used without the author's machine or session?

Read both skill files named in the packet — `reproducible-codebase` for code and
scripts, `write-for-the-clone` for documentation — and apply each where relevant.
Without them this lens is partial.

- Check that documented commands and configuration correspond to the implementation
  in the candidate.
- Identify dependencies on files, tools, or settings absent from the declared setup.
- Respect declared platform support, valid domain constants, scoped historical
  evidence, and exploratory or illustrative exceptions. A location alone does not
  decide whether work is durable.
- Do not demand configuration, containers, or platform support nobody declared.
- Respect a declared relaxation. A repository can state in its agent instructions
  (`AGENTS.md`, `CLAUDE.md`) that it accepts named local shortcuts for now, for
  example an absolute path to a sibling checkout used as a reference. Read that
  declaration from the candidate tree. The packet can state a relaxation in its
  lens inputs: one the human gave for this review, or one quoted from the author's
  untracked `CLAUDE.local.md`. Do not read that file yourself.
- Inside the declared scope, report no finding and no note. List each covered
  instance once under *Questions and limitations* as `accepted by declaration`, with
  its file and line. When the candidate itself adds or widens the declaration, say
  so there too.
- A relaxation covers only what it names. Report as usual a shortcut it does not
  name, and any local dependency in what the candidate ships, publishes, or runs in
  CI. It never covers secrets, personal data, or a disclosure rule of the repository.
- Do not infer a relaxation from the age, size, or state of the repository.

Evidence: the documented step, the missing prerequisite or the hidden assumption,
and the failure it causes in a supported environment or for the intended reader. A
setup that differs from the author's is not evidence by itself.
