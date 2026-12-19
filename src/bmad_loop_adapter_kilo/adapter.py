"""Kilo HTTP adapter — subclass of bmad-loop's ``opencode-http`` adapter.

Kilo (``kilocode``, an OpenCode fork) reads ``KILO_*`` env vars instead of
``OPENCODE_*`` and uses the basic-auth username ``kilo`` instead of ``opencode``;
everything else (HTTP/SSE API, event frames, message/usage schemas) matches
OpenCode (verified live against kilo 7.5.x).
"""

from __future__ import annotations

import os

from bmad_loop.adapters.base import SessionSpec
from bmad_loop.adapters.opencode_http import (
    OpencodeDevAdapter,
    OpencodeHttpAdapter,
    OpencodeServerError,
    _ServerSession,
    _parse_sse_lines,
)

KILO_AUTH_USER = "kilo"
KILO_DISABLE_EXTERNAL_SKILLS = "KILO_DISABLE_EXTERNAL_SKILLS"
KILO_SERVER_PASSWORD = "KILO_SERVER_PASSWORD"
KILO_CONFIG_CONTENT = "KILO_CONFIG_CONTENT"


class KiloHttpAdapter(OpencodeHttpAdapter):
    """opencode-http adapter tuned for the Kilo CLI."""

    def _session_env(self, spec: SessionSpec, password: str) -> dict[str, str]:
        env = {
            key: value
            for key, value in {**os.environ, **self.profile.env, **spec.env}.items()
            if not key.startswith("OPENCODE_")
        }
        return {
            **env,
            KILO_DISABLE_EXTERNAL_SKILLS: "1",
            KILO_SERVER_PASSWORD: password,
            KILO_CONFIG_CONTENT: self._config_content(spec),
        }

    def _make_client(self, sess: _ServerSession):
        return self._httpx.Client(
            base_url=sess.base_url,
            auth=(KILO_AUTH_USER, sess.password),
            timeout=self._httpx.Timeout(10.0, connect=5.0),
        )

    def _sse_loop(self, sess: _ServerSession) -> None:
        httpx = self._httpx
        while not sess.sse_stop.is_set():
            try:
                with httpx.Client(
                    base_url=sess.base_url,
                    auth=(KILO_AUTH_USER, sess.password),
                    timeout=httpx.Timeout(5.0, read=self.sse_read_timeout_s),
                ) as client:
                    with client.stream("GET", "/event") as resp:
                        if resp.status_code != 200:
                            raise OpencodeServerError(f"/event -> {resp.status_code}")
                        sess.sse_connected.set()
                        for event in _parse_sse_lines(resp.iter_lines()):
                            if sess.sse_stop.is_set():
                                return
                            self._dispatch_sse(sess, event)
            except Exception:
                pass
            if sess.sse_stop.is_set():
                return
            sess.events.put("gap")
            sess.sse_stop.wait(self.reconnect_sleep_s)


class KiloDevAdapter(KiloHttpAdapter, OpencodeDevAdapter):
    """Dev/review adapter for kilo; reuses OpencodeDevAdapter's dev lifecycle."""
