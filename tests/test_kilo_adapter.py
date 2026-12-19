"""Standalone package tests for the Kilo adapter.

Covers only this package's deltas from bmad-loop's bundled ``opencode-http``
family: the ``kilo`` profile, the ``kilo-http`` kind registration, the
``KILO_*`` session env, and the ``kilo`` basic-auth username. Transport
behavior itself is owned by the base adapter upstream.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import bmad_loop_adapter_kilo as kilo_pkg
from bmad_loop.adapters.base import SessionSpec
from bmad_loop.adapters.profile import CLIProfile
from bmad_loop.adapters.registry import get_adapter_kind, known_adapter_kinds
from bmad_loop.policy import LimitsPolicy, Policy

from bmad_loop_adapter_kilo.adapter import (
    KILO_AUTH_USER,
    KILO_CONFIG_CONTENT,
    KILO_DISABLE_EXTERNAL_SKILLS,
    KILO_SERVER_PASSWORD,
    KiloDevAdapter,
    KiloHttpAdapter,
)
from bmad_loop_adapter_kilo.profile import make_kilo_profile, provide_kilo_profiles


def _policy() -> Policy:
    return Policy(limits=LimitsPolicy())


def _adapter(tmp_path: Path) -> KiloHttpAdapter:
    return KiloHttpAdapter(
        run_dir=tmp_path / "run",
        policy=_policy(),
        profile=make_kilo_profile(),
        binary="kilo",
    )


def test_profile_selects_kilo_http():
    profile = make_kilo_profile()
    assert isinstance(profile, CLIProfile)
    assert profile.name == "kilo"
    assert profile.binary == "kilo"
    assert profile.adapter == "kilo-http"
    assert profile.hooks.dialect == "none"
    assert profile.skill_tree == ".claude/skills"
    assert profile.usage_parser == "none"
    # No captured kilo outage line exists, so this ships inert by design.
    assert profile.env_fault_patterns == ()


def test_provider_returns_kilo_profile():
    assert [p.name for p in provide_kilo_profiles()] == ["kilo"]


def test_adapter_kind_registered_on_import():
    assert kilo_pkg.__name__ == "bmad_loop_adapter_kilo"
    assert "kilo-http" in known_adapter_kinds()
    kind = get_adapter_kind("kilo-http")
    assert kind.needs_mux is False
    builder = kind.load()
    assert builder.plain is KiloHttpAdapter
    assert builder.dev is KiloDevAdapter


def test_dev_adapter_reuses_opencode_dev_lifecycle():
    from bmad_loop.adapters.opencode_http import OpencodeDevAdapter

    assert issubclass(KiloDevAdapter, KiloHttpAdapter)
    assert issubclass(KiloDevAdapter, OpencodeDevAdapter)


def test_session_env_uses_kilo_prefix(tmp_path):
    adapter = _adapter(tmp_path)
    spec = SessionSpec(
        task_id="t", role="triage", prompt="p", cwd=tmp_path,
        env={"BMAD_LOOP_TASK_ID": "t"},
    )
    env = adapter._session_env(spec, "sekrit")
    assert env["BMAD_LOOP_TASK_ID"] == "t"
    assert env[KILO_SERVER_PASSWORD] == "sekrit"
    assert env[KILO_DISABLE_EXTERNAL_SKILLS] == "1"
    json.loads(env[KILO_CONFIG_CONTENT])
    assert "OPENCODE_SERVER_PASSWORD" not in env
    assert "OPENCODE_CONFIG_CONTENT" not in env


def test_session_env_scrubs_inherited_opencode_vars(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENCODE_SERVER_PASSWORD", "stale")
    monkeypatch.setenv("OPENCODE_CONFIG_CONTENT", "{}")
    adapter = _adapter(tmp_path)
    spec = SessionSpec(task_id="t", role="triage", prompt="p", cwd=tmp_path)
    env = adapter._session_env(spec, "sekrit")
    assert not any(key.startswith("OPENCODE_") for key in env)
    assert env[KILO_SERVER_PASSWORD] == "sekrit"


def test_config_content_hermetic_skills(tmp_path):
    adapter = _adapter(tmp_path)
    spec = SessionSpec(task_id="t", role="triage", prompt="p", cwd=tmp_path)
    config = json.loads(adapter._config_content(spec))
    assert config["permission"] == "allow"
    assert config["skills"]["paths"] == [str(tmp_path / ".claude" / "skills")]
    assert "model" not in config


def test_make_client_authenticates_as_kilo(tmp_path):
    from bmad_loop_adapter_kilo import adapter as adapter_mod

    adapter = _adapter(tmp_path)
    sess = adapter_mod._ServerSession.__new__(adapter_mod._ServerSession)
    sess.base_url = "http://127.0.0.1:9999"
    sess.password = "sekrit"
    client = adapter._make_client(sess)
    auth = client._auth
    assert auth is not None
    req = client.build_request("GET", "http://127.0.0.1:9999/global/health")
    authed = list(auth.sync_auth_flow(req))[0]
    expected = "Basic " + base64.b64encode(b"kilo:sekrit").decode()
    assert authed.headers["Authorization"] == expected
    assert KILO_AUTH_USER == "kilo"
