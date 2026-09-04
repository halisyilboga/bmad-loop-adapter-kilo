# bmad-loop-adapter-kilo

Community [bmad-loop](https://github.com/bmad-code-org/bmad-loop) adapter +
profile for the **Kilo** coding agent — the `kilo` CLI
([`@kilocode/cli`](https://www.npmjs.com/package/@kilocode/cli), an OpenCode fork).

Kilo is driven over its local HTTP/SSE server (`kilo serve`) exactly like
OpenCode, but the fork reads `KILO_*` env vars and authenticates with the
basic-auth username `kilo`. This package subclasses bmad-loop's bundled
`opencode-http` adapter to make those two facts right — no core edits needed.

> Status: community plugin. Upstream keeps only a small set of bundled
> adapters, so Kilo lives here as an out-of-tree package following the
> [adapter-authoring guide](https://github.com/bmad-code-org/bmad-loop/blob/main/docs/adapter-authoring-guide.md#shipping-a-new-adapter-class-out-of-tree).

## What it provides

- Adapter kind **`kilo-http`** (registers via the `bmad_loop.adapters` entry
  point on import; `needs_mux=False`, hookless HTTP/SSE).
- Profile **`kilo`** (provided via the `bmad_loop.profiles` entry point):
  `binary = "kilo"`, `adapter = "kilo-http"`, hookless
  (`[hooks] dialect = "none"`), skills in `.claude/skills/`,
  `model` as `provider/model`.

## Requirements

- `bmad-loop >= 0.11` with the `[opencode]` extra (for `httpx`)
- `kilo` CLI on `PATH` (verified against 7.5.x)
- `kilo auth login` once per machine, so headless servers reuse stored credentials

## Install

```bash
uv tool install "bmad-loop[opencode]>=0.11" --with bmad-loop-adapter-kilo
# or from a local checkout:
uv tool install "bmad-loop[opencode]>=0.11" --with /path/to/bmad-loop-adapter-kilo
```

## Use in a project

```bash
bmad-loop init --cli kilo --project .
bmad-loop adapters      # should list: kilo-http ... kilo
```

To make Kilo the default driver for every stage, set in
`.bmad-loop/policy.toml` (machine-local, gitignored):

```toml
[adapter]
name = "kilo"
```

## Notes

- Session env vars are `KILO_DISABLE_EXTERNAL_SKILLS` /
  `KILO_SERVER_PASSWORD` / `KILO_CONFIG_CONTENT`. Verified live: with only
  `OPENCODE_*` set, `kilo serve` warns `KILO_SERVER_PASSWORD is not set` and
  starts unsecured; with `KILO_*` set it authenticates (`-u kilo:<pw>`);
  `-u opencode:<pw>` gets 401.
- `env_fault_patterns` ships **inert by design**: no captured Kilo outage line
  exists yet, and an unverified pattern firing on a healthy session would pause
  a run. Extend via a project overlay (`.bmad-loop/profiles/`) once a real
  Kilo log line is captured.

## Develop

```bash
uv sync --extra test
uv run pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
