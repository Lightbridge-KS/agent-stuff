# Lens: prose

Would an intended reader rely on a claim that is false or misleading?

Check the claims that the candidate adds or changes in human-facing prose against
the candidate tree, the documented constraints, and the sources in the packet.

- Review only the lines the candidate adds or changes, in documents whose first
  reader is a person. Agent-facing files and working records are out. No file in
  scope: return `Skipped: no human-facing prose changed`.
- Show the wrong action or the wrong expectation that the wording creates. A claim
  with no citation is not a false claim.
- Do not polish style, score writing patterns, or suggest a cosmetic rewrite. Style
  is not a note either.
- A setup instruction that does not work goes under reproducibility, once.

Evidence: the quoted claim, the lines or the source that contradict it, and what
the reader does wrong as a result.
