# OpenClaw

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
