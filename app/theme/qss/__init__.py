from __future__ import annotations

from .context import QssContext
from . import (
    global_,
    shell,
    cards,
    pages,
    buttons,
    inputs,
    progress,
    scrollbars,
    table,
    labels,
    overlays,
    property_roles,
    timer,
    trigger_editor,
)

__all__ = ["QssContext", "collect"]

_FRAGMENTS = [
    global_,
    shell,
    cards,
    pages,
    buttons,
    inputs,
    progress,
    scrollbars,
    table,
    labels,
    overlays,
    property_roles,
    timer,
    trigger_editor,
]


def collect(ctx: QssContext) -> str:
    header = (
        f"/**\n"
        f" * Gravity Nexus — Generated Stylesheet\n"
        f" * Theme   : {ctx.spec_name}\n"
        f" * Base pt : {ctx.base_pt}\n"
        f" * Source  : app/theme/qss/  –  DO NOT edit this output directly.\n"
        f" */"
    )
    parts = [header] + [f.build(ctx) for f in _FRAGMENTS]
    return "\n".join(parts)
