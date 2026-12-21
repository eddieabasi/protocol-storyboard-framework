# Protocol Storyboard Framework

A small TDD framework for protocol compliance testing. You describe expected MCP, A2A, or HTTP decision-profile exchanges as storyboards, point the runner at a real or mock agent, and get a step-level report when behavior diverges.

The example suite covers three advertising-agent flows:

- **Discovery** over an MCP-style tools interface
- **Negotiation** over an A2A-style `message/send` exchange
- **Decision** over an HTTP serve-time profile (`GET /health`, `POST /decide`)

## Local setup

```bash
uv sync
uv run pytest
uv run storyboard list examples/storyboards
uv run storyboard run examples/storyboards --agent examples.mock_agent:MockProtocolAgent
```

Python 3.11+ is required. `uv sync` installs the framework, pytest, and Hypothesis.

## Storyboard format

Storyboards are YAML or JSON documents. Each file has an `id`, `name`, `protocol` (`mcp`, `a2a`, or `http`), optional `description`, optional named `fixtures`, optional `context`, and an ordered `steps` list.

```yaml
id: discovery
name: MCP inventory discovery
protocol: mcp
fixtures:
  campaigns: ../fixtures/campaigns.yaml
context:
  geo: US
steps:
  - id: discover
    send:
      jsonrpc: "2.0"
      id: discover-1
      method: tools/call
      params:
        name: discover_inventory
        arguments:
          geo: "{{ context.geo }}"
          max_floor_cpm: "{{ fixtures.campaigns.retail.max_cpm }}"
    expect:
      result:
        isError: false
    assertions:
      - path: result.structuredContent.matches
        min_length: 1
```

Each step must include `send` and at least one of `expect` or `assertions`.

`expect` is a partial match: extra fields on the agent response are allowed, missing or different expected fields fail the step.

Assertion matchers:

| Matcher | Meaning |
| --- | --- |
| `equals` / `not_equals` | Exact value |
| `exists` | Path is present (`true`) or absent (`false`) |
| `type` | `string`, `number`, `boolean`, `list`, `object`, or `null` |
| `contains` | Substring, list membership, or partial object match |
| `min_length` / `max_length` | Size of a string, list, or object |
| `gte` / `lte` | Numeric bounds |
| `matches` | Regular expression |
| `one_of` | Membership in a list of allowed values |
| `required_keys` | Contract check that an object has the listed keys |

Paths use dotted names and list indexes, for example `result.tools[0].name`.

Placeholders:

- `{{ context.geo }}` reads storyboard `context`
- `{{ fixtures.campaigns.retail.max_cpm }}` reads a loaded fixture
- A string that is only a placeholder keeps the fixture's original type

## Write a new storyboard

1. Add a YAML file under `examples/storyboards/` or your own suite directory.
2. Choose `protocol: mcp`, `a2a`, or `http`.
3. Declare fixtures relative to the storyboard file.
4. Write one step per request/response turn.
5. Run it:

```bash
uv run storyboard run path/to/your.yaml --agent your_package.agent:YourAgent
```

A pytest example lives in `examples/test_with_pytest.py`.

## Integrate an agent

The runner calls `agent.exchange(protocol, message)` and expects a protocol-shaped response.

```python
class YourAgent:
    def exchange(self, protocol: str, message: dict) -> dict:
        if protocol == "mcp":
            return self.handle_mcp(message)
        if protocol == "a2a":
            return self.handle_a2a(message)
        return self.handle_http(message)
```

Response shapes the contract checkers expect:

- **MCP**: JSON-RPC 2.0 object with the same `id` as the request and exactly one of `result` or `error`
- **A2A**: JSON-RPC 2.0 result with `kind: message`, `role: agent`, and a non-empty `parts` list
- **HTTP**: `{status, body}`. A successful `POST /decide` body needs `decision` (`serve`, `suppress`, `bid_adjust`, `choose_variant`, or `log_only`) and a `reason`

Helpers for building requests live in `framework.protocols.mcp`, `framework.protocols.a2a`, and `framework.protocols.http_profile`.

You can also pass a callable `(protocol, message) -> response`.

## pytest usage

```python
from framework.pytest_plugin import assert_storyboard_passed
from framework.runner import run_storyboard_file

def test_discovery(agent):
    result = run_storyboard_file("examples/storyboards/discovery.yaml", agent)
    assert_storyboard_passed(result)
```

A failed storyboard raises `AssertionError` with the storyboard id, step number, step id, assertion path, expected value, actual value, request, and response.

## Contract and property checks

Before storyboard assertions run, the runner applies a protocol contract:

- MCP responses must echo the request id
- A2A responses must be agent messages with parts
- HTTP `/decide` responses must use a known decision and a reason

Hypothesis tests in `tests/unit/test_properties.py` check path lookup, partial matching, and typed fixture interpolation.

## CI usage

GitHub Actions runs `uv sync --frozen && uv run pytest` on push and pull request (`.github/workflows/pytest.yml`). A failing storyboard fails the job.

`cloudbuild.yaml` is the same gate for an existing Cloud Build trigger. It does not create GCP resources. To use it, point a trigger at this file in a project you already operate.

## Project layout

```
framework/           Storyboard loader, runner, assertions, protocol helpers, CLI
examples/            Mock agent, fixtures, and discovery/negotiation/decision storyboards
tests/unit           Parsing, fixtures, assertions, contracts, protocol builders
tests/integration    Runner, failure reports, CLI, and example storyboards
```
