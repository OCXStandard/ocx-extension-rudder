"""The ocx-rudder CLI validates and converts rudder models."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from ocx_rudder.cli import app
from ocx_rudder.convert import OCX_RU

EXAMPLE = Path(__file__).parents[1] / "example-models" / "OCXTest1011.3docx"
runner = CliRunner()


def write(path: Path, xml: str) -> Path:
    path.write_text(xml, encoding="utf-8")
    return path


def test_validate_invalid_model_writes_report(tmp_path):
    model = write(tmp_path / "m.3docx", f'<ocxRU:RudderDocument xmlns:ocxRU="{OCX_RU}" schemaVersion="1.0.0"/>')
    result = runner.invoke(app, ["validate", str(model)])
    assert result.exit_code == 1, result.output
    assert "INVALID" in result.output
    assert (tmp_path / "m.validation.json").exists()


def test_validate_malformed_model(tmp_path):
    result = runner.invoke(app, ["validate", str(write(tmp_path / "m.3docx", "<not xml"))])
    assert result.exit_code == 2


def test_convert_rejects_non_1x_document(tmp_path):
    model = write(tmp_path / "m.3docx", f'<ocxRU:RudderDocument xmlns:ocxRU="{OCX_RU}" schemaVersion="2.0.0"/>')
    result = runner.invoke(app, ["convert", str(model)])
    assert result.exit_code == 1
    assert "Not a rudder 1.x document" in result.output


@pytest.mark.skipif(not EXAMPLE.exists(), reason="example model is not committed")
def test_converted_example_model_lacks_calculation_data(tmp_path):
    output = tmp_path / "converted.3docx"
    result = runner.invoke(app, ["convert", str(EXAMPLE), "-o", str(output), "--validate"])
    assert result.exit_code == 1, result.output
    assert "INVALID" in result.output
    assert "RudderOutline" in result.output
