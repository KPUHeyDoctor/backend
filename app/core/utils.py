"""Case conversion utilities (`snake_to_camel`, `camel_to_snake`) for Python <-> Frontend JSON boundaries."""

import re
from typing import Any, Mapping

_ACRONYM_BOUNDARY_RE = re.compile(r"(.)([A-Z][a-z]+)")
_LOWER_TO_UPPER_RE = re.compile(r"([a-z0-9])([A-Z])")
_MULTI_UNDERSCORE_RE = re.compile(r"_+")


class CaseConverter:
    """Object-oriented utility for converting identifiers and JSON payloads between snake_case and camelCase."""

    @staticmethod
    def snake_to_camel(text: str) -> str:
        """Convert a `snake_case` identifier string into `camelCase`.

        Examples:
            >>> CaseConverter.snake_to_camel("user_name")
            'userName'
            >>> CaseConverter.snake_to_camel("is_confirmed")
            'isConfirmed'
            >>> CaseConverter.snake_to_camel("token")
            'token'

        Args:
            text: Input `snake_case` string.

        Returns:
            Converted `camelCase` string.
        """
        if not text or "_" not in text:
            return text

        leading_count = len(text) - len(text.lstrip("_"))
        trailing_count = len(text) - len(text.rstrip("_"))
        core = text.strip("_")
        if not core:
            return text

        parts = [part for part in core.split("_") if part]
        if not parts:
            return text

        camel_core = parts[0] + "".join(part[:1].upper() + part[1:] for part in parts[1:])
        return ("_" * leading_count) + camel_core + ("_" * trailing_count)

    @staticmethod
    def camel_to_snake(text: str) -> str:
        """Convert a `camelCase` or `PascalCase` identifier string into `snake_case`.

        Handles acronyms cleanly (e.g., `userID` -> `user_id`, `HTTPSConnection` -> `https_connection`).

        Examples:
            >>> CaseConverter.camel_to_snake("userName")
            'user_name'
            >>> CaseConverter.camel_to_snake("HTTPSConnection")
            'https_connection'

        Args:
            text: Input `camelCase` or `PascalCase` string.

        Returns:
            Converted `snake_case` string.
        """
        if not text:
            return text

        leading_count = len(text) - len(text.lstrip("_"))
        trailing_count = len(text) - len(text.rstrip("_"))
        core = text.strip("_")
        if not core:
            return text

        step1 = _ACRONYM_BOUNDARY_RE.sub(r"\1_\2", core)
        step2 = _LOWER_TO_UPPER_RE.sub(r"\1_\2", step1)
        normalized = _MULTI_UNDERSCORE_RE.sub("_", step2).lower()
        return ("_" * leading_count) + normalized + ("_" * trailing_count)

    @classmethod
    def convert_keys_to_camel(cls, data: Any) -> Any:
        """Recursively convert all dictionary keys in a payload from `snake_case` to `camelCase`."""
        if isinstance(data, Mapping):
            return {
                (cls.snake_to_camel(k) if isinstance(k, str) else k): cls.convert_keys_to_camel(v)
                for k, v in data.items()
            }
        if isinstance(data, list):
            return [cls.convert_keys_to_camel(item) for item in data]
        if isinstance(data, tuple):
            return tuple(cls.convert_keys_to_camel(item) for item in data)
        return data

    @classmethod
    def convert_keys_to_snake(cls, data: Any) -> Any:
        """Recursively convert all dictionary keys in a payload from `camelCase` to `snake_case`."""
        if isinstance(data, Mapping):
            return {
                (cls.camel_to_snake(k) if isinstance(k, str) else k): cls.convert_keys_to_snake(v)
                for k, v in data.items()
            }
        if isinstance(data, list):
            return [cls.convert_keys_to_snake(item) for item in data]
        if isinstance(data, tuple):
            return tuple(cls.convert_keys_to_snake(item) for item in data)
        return data


def snake_to_camel(text: str) -> str:
    """Convert a `snake_case` string to `camelCase`."""
    return CaseConverter.snake_to_camel(text)


def camel_to_snake(text: str) -> str:
    """Convert a `camelCase` or `PascalCase` string to `snake_case`."""
    return CaseConverter.camel_to_snake(text)


def convert_keys_to_camel(data: Any) -> Any:
    """Recursively convert mapping keys from `snake_case` to `camelCase`."""
    return CaseConverter.convert_keys_to_camel(data)


def convert_keys_to_snake(data: Any) -> Any:
    """Recursively convert mapping keys from `camelCase` to `snake_case`."""
    return CaseConverter.convert_keys_to_snake(data)
