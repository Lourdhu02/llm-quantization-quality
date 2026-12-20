from typing import Any

import pyarrow as pa

from quantkld.errors import IntegrityError

EXTENSION_METADATA_KEY = b"ARROW:extension:name"


def prompts_schema() -> Any:
    return pa.schema(
        [
            pa.field("prompt_id", pa.string(), nullable=False),
            pa.field("group", pa.string(), nullable=False),
            pa.field("token_ids", pa.list_(pa.int32()), nullable=False),
            pa.field("score_mask", pa.list_(pa.bool_()), nullable=False),
        ]
    )


def topk_schema(k_ref: int) -> Any:
    return pa.schema(
        [
            pa.field("prompt_id", pa.string(), nullable=False),
            pa.field("position", pa.int32(), nullable=False),
            pa.field("actual_id", pa.int32(), nullable=False),
            pa.field("actual_logprob", pa.float32(), nullable=False),
            pa.field("top_ids", pa.list_(pa.int32(), k_ref), nullable=False),
            pa.field("top_logprobs", pa.list_(pa.float32(), k_ref), nullable=False),
        ]
    )


def type_matches(actual: Any, expected: Any) -> bool:
    if pa.types.is_fixed_size_list(expected):
        return bool(
            pa.types.is_fixed_size_list(actual)
            and actual.list_size == expected.list_size
            and actual.value_type.equals(expected.value_type)
        )
    if pa.types.is_list(expected):
        return bool(pa.types.is_list(actual) and actual.value_type.equals(expected.value_type))
    return bool(actual.equals(expected))


def field_has_extension(field: Any) -> bool:
    metadata = field.metadata or {}
    if EXTENSION_METADATA_KEY in metadata:
        return True
    value_field = getattr(field.type, "value_field", None)
    return value_field is not None and field_has_extension(value_field)


def check_schema(actual: Any, expected: Any, file_name: str) -> None:
    actual_names = [field.name for field in actual]
    expected_names = [field.name for field in expected]
    if actual_names != expected_names:
        raise IntegrityError(
            f"{file_name}: columns {actual_names} do not match the expected {expected_names}"
        )
    for actual_field, expected_field in zip(actual, expected, strict=True):
        if field_has_extension(actual_field) or isinstance(actual_field.type, pa.ExtensionType):
            raise IntegrityError(f"{file_name}: column {actual_field.name} uses an extension type")
        if not type_matches(actual_field.type, expected_field.type):
            raise IntegrityError(
                f"{file_name}: column {actual_field.name} has type {actual_field.type}, "
                f"expected {expected_field.type}"
            )
