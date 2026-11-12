#  Copyright (c) 2023. OCX Consortium https://3docx.org. See the LICENSE
"""Validate a rudder model (.3docx) against the OCX rudder extension schema.

Use the CLI: ``ocx-rudder validate MODEL.3docx``.
"""

import re
import ssl
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import xmlschema
from lxml import etree

SCHEMA = Path(__file__).parents[1] / "OCX_ext_rudder.xsd"
CACHE_DIR = Path(tempfile.gettempdir()) / "ocx-rudder-schemas"


def _uri_mapper(cache_dir: Path):
    """Return a mapper that downloads remote schema imports once into ``cache_dir``.

    The 3docx.org certificate chain fails Python's strict X.509 checks (3.13+), so strict mode is relaxed.
    """
    ctx = ssl.create_default_context()
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT

    def mapper(uri: str) -> str:
        if not uri.startswith(("http://", "https://")):
            return uri
        cache_dir.mkdir(parents=True, exist_ok=True)
        file = cache_dir / re.sub(r"[^A-Za-z0-9._-]", "_", uri)
        if not file.exists():
            with urllib.request.urlopen(uri, context=ctx, timeout=60) as response:
                file.write_bytes(response.read())
        return file.as_uri()

    return mapper


def load_schema(schema_class=xmlschema.XMLSchema10, cache_dir: Path = CACHE_DIR, schema: Path = SCHEMA, **kwargs):
    """Load the rudder schema with its remote imports resolved through a local cache."""
    return schema_class(schema, uri_mapper=_uri_mapper(cache_dir), **kwargs)


def validate(model: Path, schema=None) -> dict:
    """Validate ``model`` and return the validation report."""
    schema = schema or load_schema()
    tree = etree.parse(str(model))
    errors = [
        {
            "line": getattr(e, "sourceline", None),
            "message": e.reason or e.message,
            "path": e.path,
        }
        for e in schema.iter_errors(tree)
    ]
    return {
        "model": str(model),
        "schema_version": tree.getroot().get("schemaVersion"),
        "valid": not errors,
        "error_count": len(errors),
        "validated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "errors": errors,
    }
