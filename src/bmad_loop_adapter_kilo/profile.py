"""The ``kilo`` CLIProfile, mirroring the bundled ``opencode-http`` profile
but driving the Kilo binary and selecting the :mod:`.adapter` ``kilo-http``
adapter kind.

Because this provider constructs :class:`CLIProfile` directly (not from TOML),
it MUST set ``adapter`` explicitly — the legacy dialect-based inference only
applies to TOML profiles.
"""

from __future__ import annotations

from bmad_loop.adapters.profile import CLIProfile, HookSpec


def make_kilo_profile() -> CLIProfile:
    return CLIProfile(
        name="kilo",
        binary="kilo",
        hooks=HookSpec(dialect="none", config_path="", events={}),
        adapter="kilo-http",
        skill_tree=".claude/skills",
        prompt_template="Use the {skill} skill now: {args}",
        usage_parser="none",
        first_run_note=(
            "run `kilo auth login` once on this machine; headless kilo servers "
            "reuse the stored credentials"
        ),
        # env_fault_patterns deliberately unseeded: no captured kilo outage line
        # exists yet, and an unverified pattern that fires on a healthy session
        # would pause the whole run. Ships inert; extend via a project profile
        # overlay in `.bmad-loop/profiles/` once a real kilo log line is captured.
    )


def provide_kilo_profiles():
    """bmad_loop.profiles entry-point provider: a callable returning the
    iterable of CLIProfile this package provides."""
    return [make_kilo_profile()]
