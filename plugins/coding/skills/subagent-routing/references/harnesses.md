# Harness bindings

Use the runtime that will dispatch the worker, not the name of the underlying model.
Native requirements outrank a preference for a second provider.

## OpenClaw

- Read `session_status` for `current`. Identify the parent from its running model,
  not the configured default. Resolve a qualified model request as given.
- For a selectable route, use this mapping:

  | Provider | Standard | Advanced |
  |---|---|---|
  | OpenAI | `gpt-terra` | `gpt-sol` |
  | Anthropic | `claude-sonnet` | `claude-opus` |

- Read **only** the aliases from the dispatching agent's effective settings:
  `openclaw models status --agent <agent-id> --json | jq '.aliases'`.
  Use the actual agent ID, not a display name. A global aliases list can be
  empty even when these mappings work. Reject absent or ambiguous mappings,
  a different provider or family, and targets outside the permitted set.
  Never assume a model version. Keep credentials and full status dumps out
  of packets and logs.
- Return both alias and resolved `provider/model`. The caller supplies `model`
  and `thinking` to `sessions_spawn`. Verify the child's own `session_status`
  with its returned session key. Compare the observed provider and model to
  the resolved target, not the alias or the parent's model. An accepted spawn
  is not execution evidence. Record effort separately; missing is unverified,
  a different value is a mismatch. Do not retry a denied route under a new name.

## Claude Code

Use the registered agent's model and effort, including any invocation override
specified by the workflow. For selectable assignments use `sonnet` or `opus`
with a supported effort. Do not pass OpenClaw aliases to native tools.

## Codex

Respect installed TOML role pins for `model` and `model_reasoning_effort`.
If selectable, resolve Terra or Sol from the active installation's native model
catalog. A requested override does not displace a pinned reviewer.

## Pi Roam and other harnesses

Pi Roam's change reviewer inherits its parent's model and thinking level in a
fresh context. For other workflows follow documented native controls. If the
harness has no selectable route, report that limit instead of guessing flags.
