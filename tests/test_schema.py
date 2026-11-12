"""The rudder schema must compile against the imported OCX schema."""

import pytest
import xmlschema

from ocx_rudder.validate import load_schema


@pytest.mark.parametrize("schema_class", [xmlschema.XMLSchema10, xmlschema.XMLSchema11])
def test_schema_compiles(schema_class, tmp_path_factory):
    schema = load_schema(schema_class, cache_dir=tmp_path_factory.getbasetemp() / "schemas", validation="lax")
    assert [e.message for e in schema.all_errors] == []
    assert schema.imports, "imported schemas were not loaded"
