"""Shared type aliases for the core layer."""

from typing import Any, TypeAlias

# JSON-like structures
JsonDict: TypeAlias = dict[str, Any]
JsonList: TypeAlias = list[Any]
JsonValue: TypeAlias = str | int | float | bool | None | JsonDict | JsonList

# Configuration types
ConfigDict: TypeAlias = dict[str, Any]

# Metadata types
MetadataDict: TypeAlias = dict[str, Any]
