# What should the reader be able to do?

- **Understand one point.** Answer in chat when a sentence, short example
  or call tree suffices. For a minimal runnable model of the mechanism, use
  `coding/toy-example`. Keep it separate from production code.
- **Compare or revisit an explanation.** Use `experiment/rich-document` for
  diagrams, tabs or side-by-side prose. If changing an input should update
  a diagram or result, choose `experiment/explorable-document`.
- **Return a decision.** Ask a simple question in chat. For a ranking,
  matrix, annotated comparison or per-item review, choose
  `productivity/ask-form` when the person has a local browser. It collects
  answers and normally archives the submission.
- **Study over multiple sessions.** Offer `productivity/teach` for explicit
  invocation in a dedicated learning workspace. A request to explain one
  module in a product repo rarely needs a course.

Consider a retry policy. A sequence diagram shows the order of events.
A timeout control shows when attempts overlap. A ranking asks the reader
which policy to adopt. The same topic needs three different workflows.

For a specified output format, see [specialist workflows](specialist-workflows.md).
