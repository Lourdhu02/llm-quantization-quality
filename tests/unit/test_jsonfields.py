from collections.abc import Callable

import pytest

from quantkld.errors import IntegrityError
from quantkld.jsonfields import FieldReader


def reader(data: object) -> FieldReader:
    return FieldReader(data, "manifest", IntegrityError)


def test_rejects_non_object() -> None:
    with pytest.raises(IntegrityError, match="expected a JSON object"):
        reader([1, 2])


def test_reads_typed_fields() -> None:
    fields = reader(
        {
            "name": "x",
            "count": 3,
            "ratio": 0.5,
            "flag": False,
            "settings": {"a": "b"},
            "ids": [1, 2],
            "nested": {"inner": "y"},
            "items": [{"z": 1}],
        }
    )
    assert fields.string("name") == "x"
    assert fields.integer("count") == 3
    assert fields.number("ratio") == 0.5
    assert fields.number("count") == 3.0
    assert fields.boolean("flag") is False
    assert fields.string_map("settings") == {"a": "b"}
    assert fields.integer_list("ids") == [1, 2]
    assert fields.child("nested").string("inner") == "y"
    assert fields.object_list("items")[0].integer("z") == 1


@pytest.mark.parametrize(
    ("data", "call", "message"),
    [
        ({}, lambda f: f.string("name"), "'name' is missing"),
        ({"name": ""}, lambda f: f.string("name"), "non-empty string"),
        ({"count": True}, lambda f: f.integer("count"), "must be an integer"),
        ({"count": 1.5}, lambda f: f.integer("count"), "must be an integer"),
        ({"ratio": "1"}, lambda f: f.number("ratio"), "must be a number"),
        ({"ratio": float("nan")}, lambda f: f.number("ratio"), "must be finite"),
        ({"flag": 1}, lambda f: f.boolean("flag"), "true or false"),
        ({"settings": {"a": 1}}, lambda f: f.string_map("settings"), "object of strings"),
        ({"ids": [1, True]}, lambda f: f.integer_list("ids"), "list of integers"),
        ({"items": {}}, lambda f: f.object_list("items"), "must be a list"),
    ],
)
def test_rejects_wrong_types(
    data: object, call: Callable[[FieldReader], object], message: str
) -> None:
    fields = reader(data)
    with pytest.raises(IntegrityError, match=message):
        call(fields)


def test_optional_fields_return_none_when_absent_or_null() -> None:
    fields = reader({"present": None})
    assert fields.optional_string("present") is None
    assert fields.optional_string("absent") is None
    assert fields.optional_number("absent") is None
    assert fields.optional_child("absent") is None


def test_error_names_the_nested_path() -> None:
    fields = reader({"model": {"id": 5}})
    with pytest.raises(IntegrityError, match=r"manifest\.model: field 'id'"):
        fields.child("model").string("id")
