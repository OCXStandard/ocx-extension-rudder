"""The rudder schema must compile against the imported OCX schema."""

import re
import ssl
import urllib.request
from pathlib import Path

import pytest
import xmlschema

SCHEMA = Path(__file__).parents[1] / "OCX_ext_rudder.xsd"


@pytest.fixture(scope="session")
def uri_mapper(tmp_path_factory):
    """Download remote imports once into a local cache.

    The 3docx.org certificate chain fails Python's strict X.509 checks (3.13+), so strict mode is relaxed.
    """
    cache = tmp_path_factory.mktemp("schemas")
    ctx = ssl.create_default_context()
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT

    def mapper(uri: str) -> str:
        if not uri.startswith(("http://", "https://")):
            return uri
        file = cache / re.sub(r"[^A-Za-z0-9._-]", "_", uri)
        if not file.exists():
            with urllib.request.urlopen(uri, context=ctx, timeout=60) as response:
                file.write_bytes(response.read())
        return file.as_uri()

    return mapper


@pytest.mark.parametrize("schema_class", [xmlschema.XMLSchema10, xmlschema.XMLSchema11])
def test_schema_compiles(schema_class, uri_mapper):
    schema = schema_class(SCHEMA, validation="lax", uri_mapper=uri_mapper)
    assert [e.message for e in schema.all_errors] == []
    assert schema.imports, "imported schemas were not loaded"
