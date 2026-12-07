# Python logging (pinned)

Only the pinned choices. For everything else, standard knowledge and the current library
docs apply. Rule numbers refer to `../SKILL.md`.

Checked on 2026-12-07 with Python 3.13 and structlog 26.1. On an older structlog, confirm
that `ExceptionDictTransformer` and `plain_traceback` exist before use. The *Third-party
loggers* table was not run.

## Library and root configuration

- **Service or application:** `structlog`, routed through stdlib `logging`. First-party and
  third-party records then leave through one handler, in one format.
- **Library or small script:** stdlib only. `log = logging.getLogger(__name__)`, no
  `structlog` dependency, no handler, no `basicConfig` at import time.
- A stdlib-only script prints the level, the logger name, and the event. It does **not**
  print `extra` fields: the default formatter drops them. A script that needs fields in
  its output is an application: it calls `configure_logging` below.
- Configuration is one function, called from the entry point. Never at import time.

```python
def configure_logging(level: int, stream: TextIO, *, service: str, env: str, version: str) -> None:
    """Call once from main(). stream: sys.stdout for a service, sys.stderr for a CLI."""
    # Same events, different renderer: an explicit setting wins, else the terminal decides.
    fmt = os.environ.get("LOG_FORMAT") or ("console" if stream.isatty() else "json")
    if fmt == "console":
        render = [structlog.dev.ConsoleRenderer(exception_formatter=structlog.dev.plain_traceback)]
    else:
        no_locals = structlog.tracebacks.ExceptionDictTransformer(show_locals=False)
        render = [structlog.processors.ExceptionRenderer(no_locals), structlog.processors.JSONRenderer()]
    static = {"service": service, "env": env, "version": version}
    shared = [
        lambda _, __, event_dict: static | event_dict,
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True, key="ts"),
    ]
    structlog.configure(
        processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            # stdlib records from libraries get the same fields and the bound context
            foreign_pre_chain=[*shared, structlog.stdlib.ExtraAdder()],
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, *render],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
```

Renderer traps:

- **Never `structlog.processors.dict_tracebacks` as it ships.** It writes the local
  variables of each frame into the record, secrets included. The `show_locals=False`
  transformer above is the fix. `ConsoleRenderer` does the same when `rich` is installed;
  `plain_traceback` is the fix there.
- Test `isatty()` on the stream the handler writes to, not on another one.
- A container started with a TTY looks like a terminal. A deployment sets `LOG_FORMAT=json`.

## Event call

```python
# service or application code
log = structlog.get_logger()
log.info("order.placed", order_id=order_id, total_cents=total)
```

```python
# library code: stdlib only; the host application renders the fields
log = logging.getLogger(__name__)
log.info("order.placed", extra={"order_id": order_id})
```

- `extra=` belongs to the stdlib logger only. On a structlog logger it becomes one nested
  field named `extra`.

- Never an f-string or `%` formatting as the event. Ruff rule sets `G` and `LOG` catch it
  in stdlib calls; enable both.
- An `extra` key that matches a `LogRecord` attribute (`name`, `message`, `module`, `args`)
  raises `KeyError`. Prefix or rename the field.

## Context binding

`structlog.contextvars` is the one mechanism. At the inbound edge: `clear_contextvars()`,
then `bind_contextvars(request_id=..., route=...)`. For a job or a message, use the
`bound_contextvars(...)` context manager. `merge_contextvars` sits in both chains above, so
library records carry the context too.

Trap: context does not reach a `ThreadPoolExecutor` worker or `loop.run_in_executor`.
Use `asyncio.to_thread`, or submit `contextvars.copy_context().run`.

## Error once

```python
try:
    return repo.get(order_id)
except RepoError as e:
    raise OrderUnavailable(order_id) from e    # wrap with context; no log call
```

The handling boundary logs once: `log.exception("order.fetch_failed", order_id=...)`.
`log.exception` is valid only inside an `except` block. Do not pass the exception object as
a field as well. Ruff `TRY400` and `TRY401` check both.

## Third-party loggers

Set their levels by name, in `configure_logging`. Known defaults to change:

| Logger | Default behaviour | Set |
|---|---|---|
| `httpx` | One INFO record per request, with the full URL | WARNING |
| `uvicorn.access` | One line per request; duplicates your own request event | Off (`access_log=False`) |
| `sqlalchemy.engine` | At INFO, each statement with its parameters | WARNING; `hide_parameters=True` on the engine |

With `logging.config.dictConfig`, set `disable_existing_loggers: False`, or loggers created
at import time go silent.

## CLI

Pass `sys.stderr` as the stream; stdout carries only the product. Default level WARNING,
`-v` INFO, `-vv` DEBUG. A stdlib-only script calls
`logging.basicConfig(stream=sys.stderr, level=...)` inside `main()`; its output has no
fields (see the root section).
