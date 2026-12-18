"""Check A2UI messages against the Scaffold catalog before they are sent, so a malformed view never reaches a browser."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

CATALOG_PATH = Path(__file__).with_name("scaffold-catalog.json")
VERSION = "1.0"
_MESSAGE_KINDS = {"createSurface", "updateComponents", "updateDataModel", "deleteSurface"}
_CHILD_FIELDS = ("children", "child")


class InvalidView(ValueError):
    """A view that breaks the catalog; the message lists every problem found."""


@cache
def catalog() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(CATALOG_PATH.read_text())
    return data


def validate_messages(messages: list[dict[str, Any]]) -> None:
    problems = [p for i, m in enumerate(messages) for p in _message_problems(i, m)]
    if problems:
        raise InvalidView("; ".join(problems))


def _message_problems(index: int, message: dict[str, Any]) -> list[str]:
    if message.get("version") != VERSION:
        return [f"message {index}: version must be {VERSION}"]
    kinds = _MESSAGE_KINDS & message.keys()
    if len(kinds) != 1:
        return [f"message {index}: needs exactly one of {sorted(_MESSAGE_KINDS)}"]
    kind = kinds.pop()
    if kind != "updateComponents":
        return []
    return _component_problems(index, message[kind].get("components", []))


def _component_problems(index: int, components: list[dict[str, Any]]) -> list[str]:
    defs = catalog()["components"]
    ids = [c.get("id") for c in components]
    problems = [f"message {index}: duplicate component ids"] if len(ids) != len(set(ids)) else []
    for component in components:
        name = component.get("component")
        if name not in defs:
            problems.append(f"{component.get('id')}: unknown component {name!r}")
            continue
        schema = {"type": "object", **defs[name], "$defs": catalog()["$defs"]}
        props = {k: v for k, v in component.items() if k not in {"id", "component"}}
        problems += [
            f"{component['id']}: {e.message}" for e in Draft202012Validator(schema).iter_errors(props)
        ]
        problems += [
            f"{component['id']}: child {c!r} does not exist" for c in _children(component) if c not in ids
        ]
    return problems


def _children(component: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for field in _CHILD_FIELDS:
        value = component.get(field)
        out += value if isinstance(value, list) else [value] if isinstance(value, str) else []
    return out
