"""The rudder schema must compile against the imported OCX schema and accept the minimal semi-spade model."""

from pathlib import Path

import pytest
import xmlschema

from ocx_rudder.validate import load_schema, validate

MINIMAL = Path(__file__).parent / "data" / "semispade_minimal.3docx"


@pytest.mark.parametrize("schema_class", [xmlschema.XMLSchema10, xmlschema.XMLSchema11])
def test_schema_compiles(schema_class, tmp_path_factory):
    schema = load_schema(schema_class, cache_dir=tmp_path_factory.getbasetemp() / "schemas", validation="lax")
    assert [e.message for e in schema.all_errors] == []
    assert schema.imports, "imported schemas were not loaded"


@pytest.fixture(scope="module")
def schema(tmp_path_factory):
    return load_schema(cache_dir=tmp_path_factory.getbasetemp() / "schemas")


def test_minimal_semispade_model_is_valid(schema):
    assert validate(MINIMAL, schema)["errors"] == []


@pytest.mark.parametrize(
    "old, new, message",
    [
        ("<ocxRU:RuleCornerIndices>0 1 2 3<", "<ocxRU:RuleCornerIndices>0 1 2<", "length has to be 4"),
        ('bearingPosition="Neck"', 'bearingPosition="Upper"', "UniqueBearingPosition"),
        ('<ocxRU:HubRef localRef="ID17"', '<ocxRU:HubRef localRef="ID999"', "IDREF 'ID999' not found"),
    ],
    ids=["three-corner-indices", "duplicate-bearing-position", "dangling-hub-ref"],
)
def test_invalid_semispade_model(schema, tmp_path, old, new, message):
    xml = MINIMAL.read_text(encoding="utf-8")
    assert old in xml
    model = tmp_path / "invalid.3docx"
    model.write_text(xml.replace(old, new, 1), encoding="utf-8")
    errors = validate(model, schema)["errors"]
    assert any(message in e["message"] for e in errors), errors
