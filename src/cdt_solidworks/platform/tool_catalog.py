"""Searchable catalog of the served MCP tools (P4 discovery layer).

Pure helper: ``build_tool_catalog`` filters the already-registered,
already-enriched tool objects from the server tool manager, so the catalog
always matches the served schema (names, descriptions, ``readOnlyHint``).
It never calls a tool and never mutates state.
"""

from __future__ import annotations

from typing import Any


def _tool_domain(name: str) -> str:
    """First ``_``-separated segment of a tool name (``part`` for ``part_cut_extrude``)."""

    return name.split("_", 1)[0] if name else ""


def _tool_summary(description: str | None) -> str:
    """First line of a tool description (the purpose line, before Side-effects)."""

    if not description:
        return ""
    return description.strip().split("\n", 1)[0].strip()


def build_tool_catalog(
    tools: Any,
    *,
    query: str | None = None,
    domain: str | None = None,
    read_only: bool | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Filter the served tools and return a bounded catalog page.

    ``query`` is a case-insensitive substring matched against tool names and
    full descriptions; ``domain`` is a case-insensitive first-segment prefix
    (``part``, ``sketch``, ``drawing``, ``system``, ...); ``read_only`` keeps
    only read-only tools (True), only mutating tools (False), or both (None).
    ``limit`` is clamped to at least 1; above the match count it returns all
    matches. ``domains`` lists the domains present in the matched entries.
    """

    needle = query.strip().lower() if query and query.strip() else None
    wanted_domain = domain.strip().lower() if domain and domain.strip() else None
    try:
        max_entries = max(1, int(limit))
    except (TypeError, ValueError):
        max_entries = 50
    entries: list[dict[str, Any]] = []
    for tool in sorted(tools, key=lambda item: str(item.name)):
        name = str(tool.name)
        annotations = getattr(tool, "annotations", None)
        is_read_only = (
            bool(getattr(annotations, "read_only_hint", False))
            if annotations is not None
            else False
        )
        if read_only is not None and is_read_only is not read_only:
            continue
        tool_domain = _tool_domain(name)
        if wanted_domain is not None and tool_domain.lower() != wanted_domain:
            continue
        description = getattr(tool, "description", None) or ""
        if needle is not None and needle not in name.lower() and needle not in description.lower():
            continue
        parameters = getattr(tool, "parameters", None) or {}
        properties = parameters.get("properties", {}) if isinstance(parameters, dict) else {}
        entries.append(
            {
                "name": name,
                "domain": tool_domain,
                "read_only": is_read_only,
                "summary": _tool_summary(description),
                "parameters": sorted(str(key) for key in properties),
            }
        )
    shown = entries[:max_entries]
    return {
        "total": len(entries),
        "returned": len(shown),
        "domains": sorted({entry["domain"] for entry in entries}),
        "tools": shown,
    }
