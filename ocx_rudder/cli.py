#  Copyright (c) 2023. OCX Consortium https://3docx.org. See the LICENSE
"""Command line interface for OCX rudder models: ``ocx-rudder validate`` and ``ocx-rudder convert``."""

import json
from pathlib import Path
from typing import Annotated

import typer
import xmlschema
from lxml import etree

from ocx_rudder import __version__
from ocx_rudder.convert import SCHEMA_VERSION, ConversionError, convert
from ocx_rudder.validate import SCHEMA, load_schema, validate

app = typer.Typer(help="Validate and convert OCX rudder models (.3docx).", no_args_is_help=True)

ModelArg = Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True, help="The .3docx model.")]


def _version(value: bool) -> None:
    if value:
        typer.echo(f"ocx-rudder {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool | None, typer.Option("--version", callback=_version, is_eager=True, help="Show the version and exit.")
    ] = None,
) -> None:
    """Validate and convert OCX rudder models (.3docx)."""


@app.command("validate")
def validate_cmd(
    model: ModelArg,
    schema: Annotated[Path, typer.Option(exists=True, dir_okay=False, help="The rudder XSD.")] = SCHEMA,
    max_errors: Annotated[int, typer.Option(help="Maximum number of errors to print.")] = 50,
) -> None:
    """Validate MODEL against the rudder schema and write MODEL.validation.json beside it.

    Exit codes: 0 = valid, 1 = validation errors, 2 = cannot validate.
    """
    try:
        report = validate(model, load_schema(schema=schema))
    except (OSError, etree.XMLSyntaxError, xmlschema.XMLSchemaException) as e:
        typer.echo(f"Cannot validate {model}: {e}", err=True)
        raise typer.Exit(2)
    sidecar = model.with_suffix(".validation.json")
    sidecar.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for error in report["errors"][:max_errors]:
        typer.echo(f"line {error['line']}: {error['message']}")
    status = "valid" if report["valid"] else f"INVALID ({report['error_count']} errors)"
    typer.echo(f"{model} (schemaVersion {report['schema_version']}): {status}. Report: {sidecar}")
    raise typer.Exit(0 if report["valid"] else 1)


@app.command("convert")
def convert_cmd(
    source: ModelArg,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", dir_okay=False, help="Default: SOURCE_v200.3docx.")
    ] = None,
    check: Annotated[bool, typer.Option("--validate", help="Validate the converted model.")] = False,
) -> None:
    """Convert a rudder 1.x model (OCX 2.8.6) to schema 2.0.0 (OCX 3.2.0).

    Exit codes: 0 = converted (and valid with --validate), 1 = conversion failed or converted model invalid.
    """
    output = output or source.with_name(f"{source.stem}_v{SCHEMA_VERSION.replace('.', '')}.3docx")
    try:
        tree = convert(source)
    except (ConversionError, OSError, etree.XMLSyntaxError) as e:
        typer.echo(f"Cannot convert {source}: {e}", err=True)
        raise typer.Exit(1)
    tree.write(str(output), xml_declaration=True, encoding="UTF-8", pretty_print=True)
    typer.echo(f"Converted {source} -> {output}")
    if check:
        validate_cmd(output)
