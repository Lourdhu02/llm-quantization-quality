import math
from typing import Any

from quantkld.errors import QuantkldError

JsonObject = dict[str, Any]


class FieldReader:
    def __init__(self, data: object, context: str, error: type[QuantkldError]) -> None:
        if not isinstance(data, dict):
            raise error(f"{context}: expected a JSON object")
        self.data: JsonObject = data
        self.context = context
        self.error = error

    def fail(self, key: str, problem: str) -> QuantkldError:
        return self.error(f"{self.context}: field '{key}' {problem}")

    def has(self, key: str) -> bool:
        return key in self.data and self.data[key] is not None

    def raw(self, key: str) -> Any:
        if key not in self.data:
            raise self.fail(key, "is missing")
        return self.data[key]

    def child(self, key: str) -> "FieldReader":
        return FieldReader(self.raw(key), f"{self.context}.{key}", self.error)

    def optional_child(self, key: str) -> "FieldReader | None":
        if not self.has(key):
            return None
        return self.child(key)

    def string(self, key: str) -> str:
        value = self.raw(key)
        if not isinstance(value, str) or not value:
            raise self.fail(key, "must be a non-empty string")
        return value

    def optional_string(self, key: str) -> str | None:
        if not self.has(key):
            return None
        return self.string(key)

    def integer(self, key: str) -> int:
        value = self.raw(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise self.fail(key, "must be an integer")
        return value

    def number(self, key: str) -> float:
        value = self.raw(key)
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise self.fail(key, "must be a number")
        if not math.isfinite(value):
            raise self.fail(key, "must be finite")
        return float(value)

    def optional_number(self, key: str) -> float | None:
        if not self.has(key):
            return None
        return self.number(key)

    def boolean(self, key: str) -> bool:
        value = self.raw(key)
        if not isinstance(value, bool):
            raise self.fail(key, "must be true or false")
        return value

    def string_map(self, key: str) -> dict[str, str]:
        value = self.raw(key)
        if not isinstance(value, dict) or not all(
            isinstance(name, str) and isinstance(item, str) for name, item in value.items()
        ):
            raise self.fail(key, "must be an object of strings")
        return dict(value)

    def integer_list(self, key: str) -> list[int]:
        value = self.raw(key)
        if not isinstance(value, list) or not all(
            isinstance(item, int) and not isinstance(item, bool) for item in value
        ):
            raise self.fail(key, "must be a list of integers")
        return list(value)

    def object_list(self, key: str) -> list["FieldReader"]:
        value = self.raw(key)
        if not isinstance(value, list):
            raise self.fail(key, "must be a list")
        return [
            FieldReader(item, f"{self.context}.{key}[{index}]", self.error)
            for index, item in enumerate(value)
        ]
