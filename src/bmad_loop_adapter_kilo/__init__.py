"""bmad-loop adapter + profile for the Kilo CLI.

Importing this package registers the ``kilo-http`` adapter kind (via the
``bmad_loop.adapters`` entry point); the ``kilo`` profile is provided
through the ``bmad_loop.profiles`` entry point.
"""

from __future__ import annotations

from bmad_loop.adapters.registry import AdapterBuilder, register_adapter

from .adapter import KiloDevAdapter, KiloHttpAdapter, OpencodeServerError
from .profile import make_kilo_profile, provide_kilo_profiles

__all__ = [
    "KiloHttpAdapter",
    "KiloDevAdapter",
    "make_kilo_profile",
    "provide_kilo_profiles",
]


def _kilo_http_builder() -> AdapterBuilder:
    return AdapterBuilder(
        plain=KiloHttpAdapter,
        dev=KiloDevAdapter,
        construct_error=(OpencodeServerError,),
    )


# Self-registration side effect: importing this module (as the module-level
# ``bmad_loop.adapters`` entry point, or via the profiles provider) registers the
# kilo-http kind. First-registration-wins means a bundled name is never shadowed.
register_adapter("kilo-http", needs_mux=False, load=_kilo_http_builder)
