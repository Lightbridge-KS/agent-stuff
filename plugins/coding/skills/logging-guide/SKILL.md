---
name: logging-guide
description: >-
  How I apply logging — pragmatic, language-agnostic, right-sized by application shape.
  Use when writing or changing code that emits logs, designing an application's logging,
  or reviewing existing logging.
  For an AI medical-device app that integrates with hospital systems, load
  `aisamd-logging-guide` as well.
metadata:
  version: "2026-12-07"
---

# Logging guide

You already know structured logging, log levels, correlation IDs, and OpenTelemetry — this
skill does not teach them. It pins **my rulings**: how much logging an application earns,
the rules that code I ship must keep, and how to grade logging that already exists.

**The stance:** a log record is **data with a schema, emitted at an edge, once per event**.
Its reader is a person or an agent in the middle of a failure. A record that does not help
that reader is cost, noise, and leak surface — delete it.

## The gate: shape and rung before pattern

Never recommend a logging pattern before placing the application. Name its shape, then its
current rung and its target rung.

| Shape | Where records go | Target rung |
|---|---|---|
| CLI or script | **stderr** — stdout is the product. A verbosity flag raises the level | L1 |
| Library | The language's standard logging abstraction, and nothing else. The host application decides the rest | none |
| Notebook or analysis | Show the frame. Logging belongs to the maintained code the notebook imports | L0–L1 |
| Batch job or worker | One stream; job start and end are boundaries | L1–L2 |
| Single service | stdout | L2 |
| Client app (browser, mobile) | Console in development; errors and chosen events go to the backend through one sink | L1–L2 |
| Several services | stdout, plus trace context that crosses each process | L3 |
| Holds must-not-lose records | Pipelines split by class | L4 |

```
L0  print, ad-hoc local files
L1  leveled, structured events to one stream; level policy written down
L2  + context bound at the edge, a correlation ID, one wide event per unit of work,
      central search
L3  + trace-to-log correlation across processes, sampling, level change at run time
L4  + pipelines split by class (diagnostic vs must-not-lose), transactional audit records,
      the event catalog as a contract, alerts from metrics
```

- **New code** is written at the target rung. **Existing code** climbs one rung per change.
- A rung above the shape's target needs a stated reason. Ask; do not assume.
- Rules 1–3, 6, 7, and 9–11 hold from L1. Rules 4 and 5 start at L2. Rule 8 is
  not a rung: it holds whenever a must-not-lose record exists.

## The rules

1. **Events, not sentences.** A record is a constant event name plus typed fields. The name
   never contains variable data: no interpolation, no concatenation. Variable data are
   fields. The outcome is a field (`outcome=failure`), not a different sentence. Put the
   unit in the field name (`duration_ms`, `size_bytes`), keep numbers as numbers, and use
   one name for one thing across the codebase.

   ```
   ✗  log.info("User " + id + " failed login after " + n + " attempts")
   ✓  log.info("auth.login", outcome="failure", user_id=id, attempt=n)
   ```

2. **Log at boundaries; pure logic stays pure.** Boundaries are: the inbound request, the
   use-case entry, each outbound call (database, HTTP, queue), queue consume and publish,
   job start and end, process start and stop. Domain rules, calculations, and transforms
   return values or raise errors. They hold no logger. A temporary DEBUG line during
   troubleshooting is the one exception, and it does not ship enabled.

3. **Handle or propagate, never both.** An error is logged once, at the place that handles
   it. A layer that passes the error on wraps it with context (the IDs it knows) and does
   not log. One failure gives one error record and one stack trace.

4. **Bind context once.** At the inbound edge, bind the correlation ID, actor, tenant, and
   route to the ambient scope. Each record inside the scope inherits them. Do not thread
   IDs through function signatures, and do not add a log call only to attach context.
   Accept an inbound ID when one arrives; create one otherwise. Carry it across each
   process and async boundary: outbound headers, message metadata, job arguments. Where
   tracing exists, the ID is the W3C trace context.

5. **One wide event per unit of work.** For each request, job, or message: collect fields
   while the work runs, then emit one record at the end, from a `finally`-equivalent, so a
   failure or a timeout also emits. It carries what ran (the route **template**, not the
   raw path), the outcome, the total duration, who asked, the cost breakdown (counts and
   timings of database, cache, and outbound calls), and the version and flags in effect.
   It replaces "started" and "finished" pairs. It does not replace the error record, which
   carries the same correlation ID.

6. **Level policy: ERROR means someone must act.**

   | Level | Meaning | Test |
   |---|---|---|
   | DEBUG | Developer detail | Off in production by default |
   | INFO | A state change, or a completed unit of work | Would an operator care that it happened? |
   | WARN | Unexpected, but handled: a retry worked, a fallback ran | Should someone look at it eventually? |
   | ERROR | The operation failed and nothing handled it | Must someone act? If not, it is not ERROR |
   | FATAL | The process cannot continue | It is about to exit |

   An expected condition — failed validation, not found, permission denied, client cancel —
   is INFO or WARN with an `outcome` field. It is never ERROR.

7. **Allow-list the fields.** Each field is chosen on purpose. Never pass a whole object, a
   request or response body, a header set, the environment, or a query with its
   parameters. Secrets and tokens never appear. Personal data appears only as an opaque ID
   or a keyed pseudonym, and only where the project permits it. Pattern-based redaction is
   the safety net, not the control. Third-party libraries log too: set their levels on
   purpose.

8. **A must-not-lose record is a domain write, not a log call.** The logging pipeline is
   best-effort: it can drop records under pressure. An audit trail, a billing event, a
   consent record — any fact whose loss is a defect — is written by the use case, in the
   same transaction as the change it records (transactional outbox). A relay then delivers
   it at least once, and the consumer removes duplicates by event ID. Where no shared
   transaction exists, write the record to durable local storage first and deliver it
   later.

9. **Only the composition root configures logging.** Code logs through the standard
   abstraction of its language or platform. Format, level, and destination are set once,
   at the entry point. A library never configures them. Application code does not know
   where records go: the destination is deployment configuration, read at the root. The
   default is a stream (stdout for a service, stderr for a CLI), and the platform collects
   it. A rolling file is valid where the host has no collector (for example an on-premises
   service); it is still chosen in configuration, never opened by application code. The
   renderer is root configuration too: readable text when a person reads the stream at a
   terminal, JSON lines otherwise. An explicit setting (`LOG_FORMAT=json|console`) wins
   over terminal detection, and a deployment sets it. Only the renderer changes: the events,
   the fields, the level of each record, and the allow-list are the same in both. Do not wrap the standard
   abstraction in a home-made facade.

10. **Logging never breaks or slows the work.** A logging failure does not fail the
    operation. Do no expensive work for a record whose level is off. Do not log once per
    item in a hot loop: aggregate, then log one summary. Buffers are bounded and the drop
    policy is explicit — DEBUG goes first. A must-not-lose record is never in this
    pipeline (rule 8).

11. **Pick the right signal.** "How many, how fast" is a metric. "Where did the time go
    across processes" is a trace. "What exactly happened" is a log. At L2, a query over
    wide events is a good answer to a new question. A standing dashboard or alert earns a
    metric. A high-cardinality ID goes on the wide event, never on a metric label.

## Tripwires

Flag these on sight. In analyse mode, each table row is a search, and each overengineering
item below it is a check.

| Tripwire | Look for | Rule |
|---|---|---|
| Print as logging | Bare print or console writes in maintained code, outside a CLI's output path | 9 |
| Interpolated message | String formatting or concatenation in the message argument | 1 |
| Log-and-rethrow | An error-level call inside a catch block that raises again | 3 |
| ERROR for an expected condition | Error-level calls on validation, not-found, and permission paths | 6 |
| Logger in pure logic | A logger import in domain, model, or pure-function modules | 2 |
| No correlation | No ID bound at the inbound edge; outbound calls and messages carry none | 4 |
| Object or body dump | A whole object, body, or header set passed as a field or a message | 7 |
| Audit through the logger | Audit, billing, or consent facts emitted by a log call | 8 |
| Log in a loop | Log calls inside per-item loops on a hot path | 10 |
| Counting by log search | A dashboard or alert built on a text query | 11 |
| Configuration outside the root | Handler, level, or format setup in a library or an inner module | 9 |
| Environment branch at an emit site | An `if debug` or `if env == "dev"` around a log call, or a second call for "pretty" output | 9 |
| stdout mixed with data | A CLI that writes diagnostics to stdout | gate |

**Overengineering** — flag these too, in my own requests as well, and push back:

- A collector, tracing, or sampling for a single-process tool with one user.
- An event catalog or generated event types before the event names are stable.
- An outbox when nobody can name the must-not-lose record.
- A home-made wrapper around the standard logging abstraction.
- Level change at run time where a restart costs nothing.

The fix is removal, not renaming.

## Two modes

**Build** — while writing or changing code. Place the shape and the rung, then keep the
rules in the code you write. This mode produces no document. The repo's own convention
(event names, field names, library) wins over the defaults here; where it breaks a rule,
say so instead of diverging silently. Logging outside the task's scope is not rewritten:
note it, and offer an analysis.

**Analyse** — reviewing logging that exists.

1. Name the shape and the current rung, with evidence.
2. Inventory the emit side: where logging is configured, which libraries emit, how many
   calls at each level, which third-party loggers are active.
3. Map the boundaries (inbound, use-case, outbound, async) and record what each one emits.
4. Walk the tripwire table. Each finding carries `file:line` evidence. Report an absent
   thing as "not found"; never invent a control.
5. (Default) Report in chat: the rung now and the next rung; the gap table below; then the three
   changes that buy the most. Write a file only on request, into the repo's own design
   docs.

Example:

```markdown
| # | Finding | Evidence | Rule | Severity | Fix |
|---|---------|----------|------|----------|-----|
```

**Severity**, in order:

1. **Critical** — a secret or personal data in a log; a must-not-lose record on the
   best-effort path; logging that can fail or block the operation.
2. **High** — no correlation across a boundary; duplicated error records; ERROR noise that
   would hide a real failure.
3. **Medium** — interpolated or unstructured messages; no level policy; narrative lines
   where a wide event belongs.
4. **Low** — drift in event names and field names.

## Decision points — ask, never silently pick

- The shape or the target rung is unclear, or the work goes above the target.
- The event naming scheme and the envelope, when the repo has none. Default: `noun.verb`,
  lower-case, dot-separated; envelope `ts`, `level`, `event`, `service`, `env`, `version`,
  and the correlation ID.
- The field-name case, when services in more than one language send records to one store.
  Each language file follows its own idiom (`order_id`, `orderId`, `OrderId`); a query
  across services then needs one case in the code, or a rename at the collector.
- Which facts are must-not-lose. Then: does a failed write fail the action (fail closed),
  or does the action continue and deliver later?
- Which identifiers are personal data in this project, and whether pseudonyms may be
  logged.
- The logging library, when the project has none.
- Retention and sampling rates. They are cost and compliance decisions.

## Language conventions

Only the pinned choices: the library, the root configuration and its renderer switch, the
event call form, context binding, the error-once idiom, third-party logger control, and CLI setup. Read the file
for the language in hand before writing or grading its logging code.

- **Python** → [references/python.md](references/python.md)
- **TypeScript** → [references/typescript.md](references/typescript.md)
- **C# / .NET** → [references/csharp.md](references/csharp.md)
- **Dart / Flutter** → [references/dart.md](references/dart.md)

A language with no file here has no pinned choice: ask for the library (see the decision
points above).

## Related skills

- `aisamd-logging-guide` — the specialisation for AI medical-device applications in
  hospitals: log planes, PHI rules, retention. Load it with this skill; where the two
  differ, it wins.
- `clean-architecture` — the layers that rule 2 names and the composition root of rule 9.
- `security-architecture` — who may read the logs, and their tamper resistance (§5.5).
- `ax-interface` — stdout for data, stderr for diagnostics, in a CLI that an agent drives.
