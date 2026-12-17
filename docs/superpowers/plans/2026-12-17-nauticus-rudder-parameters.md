# Nauticus rudder parameters in schema 2.0.0: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the unpublished rudder schema 2.0.0 (`OCX_ext_rudder.xsd`) so that a semi-spade rudder document carries
all the geometry, bearing and part-role data needed by the Nauticus Hull rudder plugin.

**Architecture:** New required *functional* elements under `SemiSpadeRudder` carry the rule-calculation data:
`RudderOutline`, `RudderHorn`, `BladePlating`, `ConeCoupling`, `PintleCoupling`, three `RudderBearing`s and
`SolidPartConnection`s. They reference the existing physical parts (`RudderStock`, `Pintle`, `CastedPart`,
`RudderPlate`) through `ocxRU:PartRef_T` (`localRef` IDREF plus `ocx:GUIDRef`). `SemiSpadeRudder_T` changes from an
unbounded choice to a sequence so that the XSD can enforce the required elements. XSD 1.0 identity constraints enforce
unique bearing and solid-part positions.

**Tech Stack:** XSD 1.0, OCX schema 3.2.0 (remote import), Python ≥ 3.10, `xmlschema`, `lxml`, `pytest`, `typer`,
`xsdata`. All tooling runs through **uv** (`uv run …`). On Windows, call the commands directly rather than through
`make`.

**Spec:** `docs/superpowers/specs/2026-12-17-nauticus-rudder-parameters-design.md`

**Before you start:**

- Schema validation downloads the OCX 3.2.0 and UnitsML schemas on first use and caches them. Tests need network
  access the first time.
- `docs/rudder_schema.md`, `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv` and `README.md` contain **uncommitted work
  by the user**. Task 4 edits them, but **ask the user before staging or committing these three files**.
- The schema version stays `2.0.0`. Do **not** run `tbump`.
- All XSD snippets below were prototyped and validated. The minimal model validates, and each negative case fails
  with the message used in the tests.

## File structure

| File                                   | Action | Responsibility |
|----------------------------------------|--------|----------------|
| `OCX_ext_rudder.xsd`                   | Modify | Schema: new functional elements, changed `SemiSpadeRudder_T`, `RudderStock_T`, `Pintle_T`, `RudderPlate_T`, `BushAllowableSurfacePressure`, `rudderProfileType` |
| `tests/data/semispade_minimal.3docx`   | Create | Hand-written minimal valid semi-spade model containing every new element |
| `tests/test_schema.py`                 | Modify | Positive and negative validation tests for the new structure |
| `tests/test_cli.py`                    | Modify | A converted 1.x model is now expected to be invalid |
| `CHANGELOG.md`                         | Modify | Record the schema changes under 2.0.0 |
| `README.md`                            | Modify | Note that converted models lack the calculation data |
| `docs/rudder_schema.md`                | Modify | Developer reference for the new elements |
| `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv` | Modify | `InSchema` / `SchemaName` columns for the rows that are now covered |

---

### Task 1: Minimal model and failing schema tests

**Files:**
- Create: `tests/data/semispade_minimal.3docx`
- Modify: `tests/test_schema.py`

- [ ] **Step 1: Create the minimal model**

Create `tests/data/semispade_minimal.3docx` with exactly this content:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<ocxRU:RudderDocument schemaVersion="2.0.0"
    xmlns:ocxRU="https://3docx.org/fileadmin/ocx_schema/extension/rudder/V200/OCX_ext_rudder.xsd"
    xmlns:ocx="https://3docx.org/fileadmin//ocx_schema//V320//OCX_Schema.xsd"
    xmlns:unitsml="urn:oasis:names:tc:unitsml:schema:xsd:UnitsMLSchema_lite-0.9.18">
  <ocx:Header time_stamp="2026-12-17T08:00:00" name="Semi-spade rudder, minimal" author="OCX Consortium"
              originating_system="Hand-written" organization="OCX Consortium" application_version="2.0.0"/>
  <ocxRU:SemiSpadeRudder id="ID1" name="Rudder R1" ocx:GUIDRef="0F8A6C1E-1B2C-4D3E-8F90-A1B2C3D4E5F6">
    <ocxRU:RudderCoordinateSystem id="ID2">
      <ocx:XRefPlanes>
        <ocx:RefPlane id="ID3" name="X0" displayGrid="true" ocx:GUIDRef="11111111-2222-3333-4444-555555555555">
          <ocx:ReferenceLocation numericvalue="0.0" unit="uM"/>
        </ocx:RefPlane>
      </ocx:XRefPlanes>
      <ocx:ZRefPlanes>
        <ocx:RefPlane id="ID4" name="Z0" displayGrid="true" ocx:GUIDRef="11111111-2222-3333-4444-555555555556">
          <ocx:ReferenceLocation numericvalue="0.0" unit="uM"/>
        </ocx:RefPlane>
      </ocx:ZRefPlanes>
    </ocxRU:RudderCoordinateSystem>
    <ocxRU:RudderOutline>
      <ocx:PolyLine3D id="ID5" isClosed="true">
        <ocx:CurveLength numericvalue="27.4" unit="uM"/>
        <ocx:Point3D coordinates="-1.2 0.0 0.0" unit="uM"/>
        <ocx:Point3D coordinates="4.0 0.0 0.0" unit="uM"/>
        <ocx:Point3D coordinates="4.0 0.0 7.85" unit="uM"/>
        <ocx:Point3D coordinates="-1.2 0.0 7.85" unit="uM"/>
      </ocx:PolyLine3D>
      <ocxRU:RuleCornerIndices>0 1 2 3</ocxRU:RuleCornerIndices>
    </ocxRU:RudderOutline>
    <ocxRU:RudderHorn id="ID6" name="Rudder horn" ocx:GUIDRef="12121212-2222-3333-4444-555555555555">
      <ocxRU:HornOutline>
        <ocx:PolyLine3D id="ID7" isClosed="true">
          <ocx:CurveLength numericvalue="10.2" unit="uM"/>
          <ocx:Point3D coordinates="-1.2 0.0 4.55" unit="uM"/>
          <ocx:Point3D coordinates="0.6 0.0 4.55" unit="uM"/>
          <ocx:Point3D coordinates="0.6 0.0 7.85" unit="uM"/>
          <ocx:Point3D coordinates="-1.2 0.0 7.85" unit="uM"/>
        </ocx:PolyLine3D>
      </ocxRU:HornOutline>
      <ocxRU:HornHeight numericvalue="3.3" unit="uM"/>
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
    </ocxRU:RudderHorn>
    <ocxRU:BladePlating>
      <ocxRU:SmallestUnsupportedWidth numericvalue="0.6" unit="uM"/>
      <ocxRU:GreatestUnsupportedWidth numericvalue="0.9" unit="uM"/>
    </ocxRU:BladePlating>
    <ocxRU:ConeCoupling coupling="Keyed">
      <ocxRU:StockRef localRef="ID12" ocx:GUIDRef="44444444-2222-3333-4444-555555555555"/>
      <ocxRU:HubRef localRef="ID11" ocx:GUIDRef="33333333-2222-3333-4444-555555555555"/>
      <ocxRU:LargestDiameter numericvalue="0.62" unit="uM"/>
      <ocxRU:MeanDiameter numericvalue="0.58" unit="uM"/>
      <ocxRU:SmallestDiameter numericvalue="0.54" unit="uM"/>
      <ocxRU:CouplingLength numericvalue="0.9" unit="uM"/>
      <ocxRU:ConeLength numericvalue="0.8" unit="uM"/>
      <ocxRU:GudgeonOuterDiameter numericvalue="0.95" unit="uM"/>
      <ocxRU:KeyMaterialRef localRef="ID52" ocx:refType="ocx:Material"/>
    </ocxRU:ConeCoupling>
    <ocxRU:PintleCoupling>
      <ocxRU:PintleRef localRef="ID15" ocx:GUIDRef="77777777-2222-3333-4444-555555555555"/>
      <ocxRU:HubRef localRef="ID17" ocx:GUIDRef="99999999-2222-3333-4444-555555555555"/>
      <ocxRU:LargestDiameter numericvalue="0.40" unit="uM"/>
      <ocxRU:MeanDiameter numericvalue="0.37" unit="uM"/>
      <ocxRU:SmallestDiameter numericvalue="0.34" unit="uM"/>
      <ocxRU:CouplingLength numericvalue="0.6" unit="uM"/>
      <ocxRU:GudgeonOuterDiameter numericvalue="0.65" unit="uM"/>
    </ocxRU:PintleCoupling>
    <ocxRU:RudderBearing bearingPosition="Upper">
      <ocxRU:JournalRef localRef="ID12" ocx:GUIDRef="44444444-2222-3333-4444-555555555555"/>
      <ocxRU:Bush id="ID20" ocx:GUIDRef="66666666-2222-3333-4444-555555555551"
                  ocxRU:rudderFunction="Stock Bush" ocx:tightness="NonTight">
        <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
        <ocxRU:OuterDiameter numericvalue="0.70" unit="uM"/>
        <ocxRU:InnerDiameter numericvalue="0.62" unit="uM"/>
        <ocxRU:Length numericvalue="0.8" unit="uM"/>
        <ocx:Thickness numericvalue="0.04" unit="uM"/>
        <ocxRU:BushAllowableSurfacePressure numericvalue="5500000" unit="uPascal"/>
      </ocxRU:Bush>
    </ocxRU:RudderBearing>
    <ocxRU:RudderBearing bearingPosition="Neck">
      <ocxRU:JournalRef localRef="ID12" ocx:GUIDRef="44444444-2222-3333-4444-555555555555"/>
      <ocxRU:Bush id="ID21" ocx:GUIDRef="66666666-2222-3333-4444-555555555552"
                  ocxRU:rudderFunction="Stock Bush" ocx:tightness="NonTight">
        <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
        <ocxRU:OuterDiameter numericvalue="0.72" unit="uM"/>
        <ocxRU:InnerDiameter numericvalue="0.64" unit="uM"/>
        <ocxRU:Length numericvalue="0.9" unit="uM"/>
        <ocx:Thickness numericvalue="0.04" unit="uM"/>
        <ocxRU:BushAllowableSurfacePressure numericvalue="5500000" unit="uPascal"/>
      </ocxRU:Bush>
    </ocxRU:RudderBearing>
    <ocxRU:RudderBearing bearingPosition="HornPintle">
      <ocxRU:JournalRef localRef="ID15" ocx:GUIDRef="77777777-2222-3333-4444-555555555555"/>
      <ocxRU:Bush id="ID22" ocx:GUIDRef="66666666-2222-3333-4444-555555555553"
                  ocxRU:rudderFunction="Pintle Bush" ocx:tightness="NonTight">
        <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
        <ocxRU:OuterDiameter numericvalue="0.46" unit="uM"/>
        <ocxRU:InnerDiameter numericvalue="0.40" unit="uM"/>
        <ocxRU:Length numericvalue="0.5" unit="uM"/>
        <ocx:Thickness numericvalue="0.03" unit="uM"/>
        <ocxRU:BushAllowableSurfacePressure numericvalue="5500000" unit="uPascal"/>
      </ocxRU:Bush>
    </ocxRU:RudderBearing>
    <ocxRU:SolidPartConnection position="Stock">
      <ocxRU:HousingRef localRef="ID11" ocx:GUIDRef="33333333-2222-3333-4444-555555555555"/>
      <ocxRU:PlateRef localRef="ID18" ocx:GUIDRef="22222222-2222-3333-4444-555555555556"/>
      <ocxRU:SolidPartHeight numericvalue="7.85" unit="uM"/>
      <ocxRU:JournalDiameter numericvalue="0.62" unit="uM"/>
      <ocxRU:HorizontalWebSpacing numericvalue="0.6" unit="uM"/>
    </ocxRU:SolidPartConnection>
    <ocxRU:RudderStock id="ID12" name="Stock" ocx:GUIDRef="44444444-2222-3333-4444-555555555555"
                       ocxRU:rudderFunction="Rudder Stock" ocx:tightness="NonTight">
      <ocx:MaterialRef localRef="ID52" ocx:refType="ocx:Material"/>
    </ocxRU:RudderStock>
    <ocxRU:RudderPlate id="ID10" name="Side plate SB" ocx:GUIDRef="22222222-2222-3333-4444-555555555555"
                       ocxRU:rudderFunction="Outer Plate" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
      <ocx:Thickness numericvalue="0.025" unit="uM"/>
    </ocxRU:RudderPlate>
    <ocxRU:RudderPlate id="ID18" name="Plate to stock housing" ocx:GUIDRef="22222222-2222-3333-4444-555555555556"
                       ocxRU:rudderFunction="Plate to Solid" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
      <ocx:Thickness numericvalue="0.026" unit="uM"/>
    </ocxRU:RudderPlate>
    <ocxRU:CastedPart id="ID11" name="Upper casting" ocx:GUIDRef="33333333-2222-3333-4444-555555555555"
                      ocxRU:rudderFunction="Upper Casting" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID51" ocx:refType="ocx:Material"/>
    </ocxRU:CastedPart>
    <ocxRU:CastedPart id="ID17" name="Lower casting" ocx:GUIDRef="99999999-2222-3333-4444-555555555555"
                      ocxRU:rudderFunction="Lower Casting" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID51" ocx:refType="ocx:Material"/>
    </ocxRU:CastedPart>
    <ocxRU:Pintle id="ID15" ocx:GUIDRef="77777777-2222-3333-4444-555555555555"
                  ocxRU:rudderFunction="Pintle" ocx:tightness="NonTight">
      <ocx:MaterialRef localRef="ID52" ocx:refType="ocx:Material"/>
    </ocxRU:Pintle>
  </ocxRU:SemiSpadeRudder>
  <ocxRU:GeneralRudderData ocxRU:rudderArrangement="Normal" ocxRU:rudderProfileType="NACA/Göttingen">
    <ocxRU:MaxServiceSpeedAhead numericvalue="15.0" unit="uKnot"/>
    <ocxRU:IceClass ocxRU:iceNotation="NONE"/>
    <ocxRU:RudderDimensions>
      <ocxRU:NeckBearingHeightHn numericvalue="8.35" unit="uM"/>
      <ocxRU:UpperBearingHeightHu numericvalue="12.043" unit="uM"/>
      <ocxRU:UpperCouplingHeightHc numericvalue="7.85" unit="uM"/>
      <ocxRU:HornPintleHeightHh numericvalue="4.55" unit="uM"/>
    </ocxRU:RudderDimensions>
  </ocxRU:GeneralRudderData>
  <ocxRU:RudderMaterials id="ID49">
    <ocx:Steel id="ID50" name="Hull steel B" ocx:grade="B">
      <ocx:Density numericvalue="7850.0" unit="uKG_per_M3"/>
      <ocx:YoungsModulus numericvalue="2.06e11" unit="uPascal"/>
      <ocx:PoissonRatio numericvalue="0.3" unit="uNoUnit"/>
      <ocx:YieldStress numericvalue="2.35e8" unit="uPascal"/>
      <ocx:UltimateStress numericvalue="4.0e8" unit="uPascal"/>
    </ocx:Steel>
    <ocxRU:CastedMaterial id="ID51" name="Steel casting NV C480UW" ocxRU:grade="C48">
      <ocx:Density numericvalue="7850.0" unit="uKG_per_M3"/>
      <ocx:YoungsModulus numericvalue="2.06e11" unit="uPascal"/>
      <ocx:PoissonRatio numericvalue="0.3" unit="uNoUnit"/>
      <ocx:YieldStress numericvalue="2.35e8" unit="uPascal"/>
      <ocx:UltimateStress numericvalue="4.8e8" unit="uPascal"/>
    </ocxRU:CastedMaterial>
    <ocxRU:ForgedMaterial id="ID52" name="Forged C48" ocxRU:grade="C48">
      <ocx:Density numericvalue="7850.0" unit="uKG_per_M3"/>
      <ocx:YoungsModulus numericvalue="2.06e11" unit="uPascal"/>
      <ocx:PoissonRatio numericvalue="0.3" unit="uNoUnit"/>
      <ocx:YieldStress numericvalue="2.45e8" unit="uPascal"/>
      <ocx:UltimateStress numericvalue="4.8e8" unit="uPascal"/>
    </ocxRU:ForgedMaterial>
  </ocxRU:RudderMaterials>
  <unitsml:UnitsML>
    <unitsml:UnitSet>
      <unitsml:Unit xml:id="uM"><unitsml:UnitName xml:lang="en-us">meter</unitsml:UnitName><unitsml:UnitSymbol type="m"/></unitsml:Unit>
      <unitsml:Unit xml:id="uKnot"><unitsml:UnitName xml:lang="en-us">knot</unitsml:UnitName><unitsml:UnitSymbol type="kn"/></unitsml:Unit>
      <unitsml:Unit xml:id="uPascal"><unitsml:UnitName xml:lang="en-us">pascal</unitsml:UnitName><unitsml:UnitSymbol type="Pa"/></unitsml:Unit>
      <unitsml:Unit xml:id="uKG_per_M3"><unitsml:UnitName xml:lang="en-us">kilogram per cubic meter</unitsml:UnitName><unitsml:UnitSymbol type="kg/m3"/></unitsml:Unit>
      <unitsml:Unit xml:id="uNoUnit"><unitsml:UnitName xml:lang="en-us">dimensionless</unitsml:UnitName><unitsml:UnitSymbol type="-"/></unitsml:Unit>
    </unitsml:UnitSet>
  </unitsml:UnitsML>
</ocxRU:RudderDocument>
```

- [ ] **Step 2: Write the failing tests**

Replace the whole content of `tests/test_schema.py` with:

```python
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
```

- [ ] **Step 3: Run the tests and confirm that they fail**

Run: `uv run pytest tests/test_schema.py -v`

Expected: `test_schema_compiles` PASSES (×2). `test_minimal_semispade_model_is_valid` FAILS with an error like
`Unexpected child with tag 'ocxRU:RudderOutline'`. At least the `three-corner-indices` and
`duplicate-bearing-position` cases FAIL, because the current schema does not know the new elements.

- [ ] **Step 4: Commit**

```powershell
git add tests/data/semispade_minimal.3docx tests/test_schema.py
git commit -m "Add minimal semi-spade model and schema tests for Nauticus data" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 2: Schema changes

**Files:**
- Modify: `OCX_ext_rudder.xsd`
- Test: `tests/test_schema.py`

The file uses tabs for indentation and CRLF line endings. Keep both.

- [ ] **Step 1: Add the identity constraints and replace `SemiSpadeRudder_T`**

In the `<xs:element name="SemiSpadeRudder">` declaration, insert these lines directly after `</xs:complexType>` and
before `</xs:element>`:

```xml
		<xs:unique name="UniqueBearingPosition">
			<xs:selector xpath="ocxRU:RudderBearing"/>
			<xs:field xpath="@bearingPosition"/>
		</xs:unique>
		<xs:unique name="UniqueSolidPartPosition">
			<xs:selector xpath="ocxRU:SolidPartConnection"/>
			<xs:field xpath="@position"/>
		</xs:unique>
```

Replace the whole `<xs:complexType name="SemiSpadeRudder_T">` with:

```xml
	<xs:complexType name="SemiSpadeRudder_T">
		<xs:annotation>
			<xs:documentation>Type definition of the semi-spade rudder. The functional elements (outline, horn, blade plating, couplings, bearings, solid part connections) carry the design data for the rule calculation and reference the physical parts.</xs:documentation>
		</xs:annotation>
		<xs:complexContent>
			<xs:extension base="ocx:EntityBase_T">
				<xs:sequence>
					<xs:element ref="ocxRU:RudderCoordinateSystem"/>
					<xs:element ref="ocxRU:RudderOutline"/>
					<xs:element ref="ocxRU:RudderHorn"/>
					<xs:element ref="ocxRU:BladePlating"/>
					<xs:element ref="ocxRU:ConeCoupling"/>
					<xs:element ref="ocxRU:PintleCoupling"/>
					<xs:element ref="ocxRU:RudderBearing" minOccurs="3" maxOccurs="3"/>
					<xs:element ref="ocxRU:SolidPartConnection" maxOccurs="2"/>
					<xs:element ref="ocxRU:RudderStock"/>
					<xs:choice minOccurs="0" maxOccurs="unbounded">
						<xs:element ref="ocxRU:RudderPlate"/>
						<xs:element ref="ocxRU:CastedPart"/>
						<xs:element ref="ocxRU:Pintle"/>
						<xs:element ref="ocxRU:Liner"/>
						<xs:element ref="ocxRU:Nut"/>
					</xs:choice>
				</xs:sequence>
			</xs:extension>
		</xs:complexContent>
	</xs:complexType>
```

- [ ] **Step 2: Make `Pintle_T/BearingThickness` optional**

In `Pintle_T`, change `<xs:element ref="ocxRU:BearingThickness">` to
`<xs:element ref="ocxRU:BearingThickness" minOccurs="0">`.

- [ ] **Step 3: Replace the `RudderStock_T` content**

In `RudderStock_T`, replace the `<xs:sequence>` (which contains `Liner`, `Bush` and `BearingThickness`) with:

```xml
				<xs:sequence>
					<xs:element ref="ocx:Diameter" minOccurs="0">
						<xs:annotation>
							<xs:documentation>The actual rudder stock diameter, dta.</xs:documentation>
						</xs:annotation>
					</xs:element>
					<xs:element ref="ocxRU:BearingThickness" minOccurs="0">
						<xs:annotation>
							<xs:documentation>The neck  bearing thickness of the rudder stock.</xs:documentation>
						</xs:annotation>
					</xs:element>
				</xs:sequence>
```

- [ ] **Step 4: Add the optional plate field widths to `RudderPlate_T`**

In `RudderPlate_T`, replace the sequence with:

```xml
				<xs:sequence>
					<xs:element ref="ocx:Thickness"/>
					<xs:element ref="ocxRU:SmallestUnsupportedWidth" minOccurs="0"/>
					<xs:element ref="ocxRU:GreatestUnsupportedWidth" minOccurs="0"/>
				</xs:sequence>
```

- [ ] **Step 5: Add the functional elements**

Insert this block directly **before** the comment block that starts the `GENERAL RUDDER DATA` section (the
`<!-- ====…==== -->` line just above `<!-- GENERAL RUDDER DATA-->`):

```xml
	<!-- ========================================================================================  -->
	<!-- RULE CALCULATION DATA (functional elements referencing the rudder parts) -->
	<!-- ========================================================================================  -->
	<xs:complexType name="PartRef_T">
		<xs:annotation>
			<xs:documentation>Type definition of a reference to a rudder part in the same document.</xs:documentation>
		</xs:annotation>
		<xs:complexContent>
			<xs:extension base="ocx:ReferenceBase_T">
				<xs:attribute ref="ocx:GUIDRef" use="required"/>
			</xs:extension>
		</xs:complexContent>
	</xs:complexType>
	<xs:element name="StockRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the RudderStock.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="PintleRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the horn Pintle.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="HubRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the CastedPart forming the hub (gudgeon) of a coupling.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="HousingRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the CastedPart forming the stock or pintle housing (solid part).</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="JournalRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the part running in the bearing: the RudderStock (upper and neck bearing) or the Pintle (horn pintle bearing).</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="PlateRef" type="ocxRU:PartRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the RudderPlate in way of the solid part.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="KeyMaterialRef" type="ocx:MaterialRef_T">
		<xs:annotation>
			<xs:documentation>Reference to the material of the coupling key. Required when the coupling is keyed.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="RudderOutline">
		<xs:annotation>
			<xs:documentation>The closed rudder outline in the rudder plane (Y = 0 in the rudder coordinate system) with the four corner points according to the rules.</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocx:PolyLine3D"/>
				<xs:element ref="ocxRU:RuleCornerIndices"/>
			</xs:sequence>
		</xs:complexType>
	</xs:element>
	<xs:element name="RuleCornerIndices">
		<xs:annotation>
			<xs:documentation>The 0-based indices of the four outline points that are corners according to the rules.</xs:documentation>
		</xs:annotation>
		<xs:simpleType>
			<xs:restriction>
				<xs:simpleType>
					<xs:list itemType="xs:nonNegativeInteger"/>
				</xs:simpleType>
				<xs:length value="4"/>
			</xs:restriction>
		</xs:simpleType>
	</xs:element>
	<xs:element name="RudderHorn" type="ocxRU:RudderHorn_T">
		<xs:annotation>
			<xs:documentation>The rudder horn of a semi-spade rudder.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:complexType name="RudderHorn_T">
		<xs:annotation>
			<xs:documentation>Type definition of the rudder horn.</xs:documentation>
		</xs:annotation>
		<xs:complexContent>
			<xs:extension base="ocx:EntityBase_T">
				<xs:sequence>
					<xs:element ref="ocxRU:HornOutline"/>
					<xs:element ref="ocxRU:HornHeight"/>
					<xs:element ref="ocxRU:LambdaHeight" minOccurs="0"/>
					<xs:element ref="ocx:MaterialRef"/>
					<xs:element ref="ocx:ExternalGeometryRef" minOccurs="0"/>
				</xs:sequence>
				<xs:attribute name="twoConjugateSupport" type="xs:boolean" default="false">
					<xs:annotation>
						<xs:documentation>True for a semi-spade rudder with 2-conjugate elastic support. LambdaHeight is then required.</xs:documentation>
					</xs:annotation>
				</xs:attribute>
				<xs:attribute name="oneSidedButtWeld" type="xs:boolean" default="false">
					<xs:annotation>
						<xs:documentation>True if the horn has one side welded butt joints where the weld root is not accessible after welding.</xs:documentation>
					</xs:annotation>
				</xs:attribute>
			</xs:extension>
		</xs:complexContent>
	</xs:complexType>
	<xs:element name="HornOutline">
		<xs:annotation>
			<xs:documentation>The closed horn outline in the rudder plane (Y = 0 in the rudder coordinate system).</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocx:PolyLine3D"/>
			</xs:sequence>
		</xs:complexType>
	</xs:element>
	<xs:element name="HornHeight" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>Height of the rudder horn, d.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="LambdaHeight" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>Height lambda of a 2-conjugate elastically supported semi-spade rudder.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="BladePlating">
		<xs:annotation>
			<xs:documentation>The governing unsupported plate field of the rudder blade plating.</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocxRU:SmallestUnsupportedWidth"/>
				<xs:element ref="ocxRU:GreatestUnsupportedWidth"/>
			</xs:sequence>
		</xs:complexType>
	</xs:element>
	<xs:element name="SmallestUnsupportedWidth" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The smaller unsupported width of a plate field, s.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="GreatestUnsupportedWidth" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The larger unsupported width of a plate field, b.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="ConeCoupling">
		<xs:annotation>
			<xs:documentation>The cone coupling of the rudder stock to the rudder.</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocxRU:StockRef"/>
				<xs:element ref="ocxRU:HubRef"/>
				<xs:element ref="ocxRU:LargestDiameter"/>
				<xs:element ref="ocxRU:MeanDiameter"/>
				<xs:element ref="ocxRU:SmallestDiameter"/>
				<xs:element ref="ocxRU:CouplingLength"/>
				<xs:element ref="ocxRU:ConeLength"/>
				<xs:element ref="ocxRU:GudgeonOuterDiameter"/>
				<xs:element ref="ocxRU:KeyMaterialRef" minOccurs="0"/>
			</xs:sequence>
			<xs:attribute name="coupling" use="required">
				<xs:annotation>
					<xs:documentation>The cone coupling type. KeyMaterialRef is required for a keyed coupling.</xs:documentation>
				</xs:annotation>
				<xs:simpleType>
					<xs:restriction base="xs:string">
						<xs:enumeration value="Keyed"/>
						<xs:enumeration value="SpecialArrangement"/>
					</xs:restriction>
				</xs:simpleType>
			</xs:attribute>
		</xs:complexType>
	</xs:element>
	<xs:element name="PintleCoupling">
		<xs:annotation>
			<xs:documentation>The cone coupling of the horn pintle.</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocxRU:PintleRef"/>
				<xs:element ref="ocxRU:HubRef"/>
				<xs:element ref="ocxRU:LargestDiameter"/>
				<xs:element ref="ocxRU:MeanDiameter"/>
				<xs:element ref="ocxRU:SmallestDiameter"/>
				<xs:element ref="ocxRU:CouplingLength"/>
				<xs:element ref="ocxRU:GudgeonOuterDiameter"/>
				<xs:element ref="ocxRU:BearingToConeLength" minOccurs="0"/>
			</xs:sequence>
			<xs:attribute name="oilInjection" type="xs:boolean" default="false">
				<xs:annotation>
					<xs:documentation>True if the pintle is mounted with oil injection and hydraulic nut. BearingToConeLength is then required.</xs:documentation>
				</xs:annotation>
			</xs:attribute>
		</xs:complexType>
	</xs:element>
	<xs:element name="LargestDiameter" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The largest cone diameter, d0.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="MeanDiameter" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The cone diameter at half the coupling length, dm.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="SmallestDiameter" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The smallest cone diameter, du.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="CouplingLength" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The length of the coupling, l.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="ConeLength" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The length of the cone, lc.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="GudgeonOuterDiameter" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The mean outer diameter of the gudgeon, da.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="BearingToConeLength" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The length between the middle of the pintle bearing and the top of the contact surface between cone coupling and pintle, la.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="RudderBearing">
		<xs:annotation>
			<xs:documentation>A rudder bearing: the journal (stock or pintle) running in a bush.</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocxRU:JournalRef"/>
				<xs:element ref="ocxRU:Bush"/>
			</xs:sequence>
			<xs:attribute name="bearingPosition" use="required">
				<xs:annotation>
					<xs:documentation>The bearing position. Upper and Neck bearings reference the RudderStock, the HornPintle bearing references the Pintle.</xs:documentation>
				</xs:annotation>
				<xs:simpleType>
					<xs:restriction base="xs:string">
						<xs:enumeration value="Upper"/>
						<xs:enumeration value="Neck"/>
						<xs:enumeration value="HornPintle"/>
					</xs:restriction>
				</xs:simpleType>
			</xs:attribute>
		</xs:complexType>
	</xs:element>
	<xs:element name="SolidPartConnection">
		<xs:annotation>
			<xs:documentation>The connection of the rudder blade plating with a solid part (stock or pintle housing).</xs:documentation>
		</xs:annotation>
		<xs:complexType>
			<xs:sequence>
				<xs:element ref="ocxRU:HousingRef"/>
				<xs:element ref="ocxRU:PlateRef"/>
				<xs:element ref="ocxRU:SolidPartHeight"/>
				<xs:element ref="ocxRU:JournalDiameter"/>
				<xs:element ref="ocxRU:HorizontalWebSpacing"/>
				<xs:element ref="ocxRU:VerticalWebSpacing" minOccurs="0"/>
			</xs:sequence>
			<xs:attribute name="position" use="required">
				<xs:annotation>
					<xs:documentation>The solid part. The Stock connection is required, the Pintle connection is optional.</xs:documentation>
				</xs:annotation>
				<xs:simpleType>
					<xs:restriction base="xs:string">
						<xs:enumeration value="Stock"/>
						<xs:enumeration value="Pintle"/>
					</xs:restriction>
				</xs:simpleType>
			</xs:attribute>
			<xs:attribute name="hasOpening" type="xs:boolean" default="false">
				<xs:annotation>
					<xs:documentation>True if the plating has an opening not closed with a full penetration welded plate.</xs:documentation>
				</xs:annotation>
			</xs:attribute>
		</xs:complexType>
	</xs:element>
	<xs:element name="SolidPartHeight" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The distance from the bottom of the rudder to the top of the solid part, HE.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="JournalDiameter" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The rudder stock diameter dc (stock part) or the horn pintle diameter dp (pintle part).</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="HorizontalWebSpacing" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The spacing between the horizontal webs, SH.</xs:documentation>
		</xs:annotation>
	</xs:element>
	<xs:element name="VerticalWebSpacing" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The spacing between the vertical webs, SV.</xs:documentation>
		</xs:annotation>
	</xs:element>
```

- [ ] **Step 6: Type `BushAllowableSurfacePressure`**

Replace the `BushAllowableSurfacePressure` declaration with:

```xml
	<xs:element name="BushAllowableSurfacePressure" type="ocx:Quantity_T">
		<xs:annotation>
			<xs:documentation>The allowable surface pressure of the bush, pa.</xs:documentation>
		</xs:annotation>
	</xs:element>
```

- [ ] **Step 7: Add the profile type `Profile with fish tail`**

In the `rudderProfileType` attribute, add this line after `<xs:enumeration value="Single plate"/>`:

```xml
				<xs:enumeration value="Profile with fish tail"/>
```

- [ ] **Step 8: Run the schema tests and confirm that they pass**

Run: `uv run pytest tests/test_schema.py -v`

Expected: all 6 tests PASS (2 × `test_schema_compiles`, `test_minimal_semispade_model_is_valid`, 3 ×
`test_invalid_semispade_model`).

- [ ] **Step 9: Commit**

```powershell
git add OCX_ext_rudder.xsd
git commit -m "Extend rudder schema 2.0.0 with Nauticus calculation data" -m "Add RudderOutline, RudderHorn, BladePlating, ConeCoupling, PintleCoupling, RudderBearing and SolidPartConnection to SemiSpadeRudder; type BushAllowableSurfacePressure; add the fish tail profile." -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 3: Converted 1.x models are now incomplete

**Files:**
- Modify: `tests/test_cli.py:37-42` (the `test_convert_example_model_is_valid` test)

- [ ] **Step 1: Run the full test suite and confirm the expected failure**

Run: `uv run pytest -v`

Expected: `test_convert_example_model_is_valid` FAILS, because the converted model has no `RudderOutline` and the
other new elements. The test is skipped if `example-models/OCXTest1011.3docx` doesn't exist. The folder is gitignored,
but it exists locally. All other tests PASS.

- [ ] **Step 2: Replace the test**

In `tests/test_cli.py`, replace the test `test_convert_example_model_is_valid` (the decorator and the function) with:

```python
@pytest.mark.skipif(not EXAMPLE.exists(), reason="example model is not committed")
def test_converted_example_model_lacks_calculation_data(tmp_path):
    output = tmp_path / "converted.3docx"
    result = runner.invoke(app, ["convert", str(EXAMPLE), "-o", str(output), "--validate"])
    assert result.exit_code == 1, result.output
    assert "INVALID" in result.output
    assert "RudderOutline" in result.output
```

- [ ] **Step 3: Run the full test suite**

Run: `uv run pytest -v`

Expected: all tests PASS. If `RudderOutline` is not in the output, read the printed validation errors. The first
error must be about the missing `ocxRU:RudderOutline` after `RudderCoordinateSystem`. If the first error is
something else, the converter output has another problem: stop and report it instead of changing the assertion.

- [ ] **Step 4: Commit**

```powershell
git add tests/test_cli.py
git commit -m "Expect converted 1.x models to lack the Nauticus calculation data" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 4: Documentation

**Files:**
- Modify: `CHANGELOG.md` (section `## 2.0.0`)
- Modify: `README.md` (section `## Model conversion and validation`)
- Modify: `docs/rudder_schema.md` (§2, §5.1, §5.4, §5.5, new §5.6, §9.3, §10, §11, §12, §12.1)
- Modify: `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv`

- [ ] **Step 1: CHANGELOG**

In `CHANGELOG.md`, under `## 2.0.0 - 2026-11-11`, append these bullets to `### Changed (breaking)`:

```markdown
 - ``SemiSpadeRudder_T`` is a sequence instead of an unbounded choice and requires the new rule calculation data:
   ``RudderOutline``, ``RudderHorn``, ``BladePlating``, ``ConeCoupling``, ``PintleCoupling``, three ``RudderBearing``s
   (``Upper``, ``Neck``, ``HornPintle``) and one or two ``SolidPartConnection``s (``Stock``, optional ``Pintle``).
 - ``RudderStock_T`` no longer contains ``Liner``, ``Bush`` and a required ``BearingThickness``; bushes are given in
   ``RudderBearing``, liners as ``Liner`` parts. ``Pintle_T/BearingThickness`` is optional.
 - ``BushAllowableSurfacePressure`` is an ``ocx:Quantity_T`` (it had no type).
```

and these bullets to `### Added`:

```markdown
 - Rule calculation data for the Nauticus Hull rudder plugin (semi-spade): rudder and horn outlines
   (``ocx:PolyLine3D`` with ``RuleCornerIndices``), horn height, material and support conditions, governing plate field
   widths (also optional per ``RudderPlate``), cone and horn pintle coupling dimensions, bearing bushes, connections
   with solid parts, and references to the hub, housing, journal and plate parts (``PartRef_T``). Design loads,
   calculation overrides and ship data are not part of the schema.
 - ``RudderStock/ocx:Diameter`` (actual stock diameter) and the ``rudderProfileType`` value ``Profile with fish tail``.
 - Minimal semi-spade model ``tests/data/semispade_minimal.3docx`` and validation tests for it.
```

- [ ] **Step 2: README**

In `README.md`, directly after the paragraph that starts `The converter adds default values`, add:

```markdown
Schema 2.0.0 also requires the rule calculation data of a semi-spade rudder (outlines, horn, couplings, bearings,
connections with solid parts). This data does not exist in 1.x models, so a converted model is reported as invalid
until the authoring tool, or a person editing the file, adds it. See [docs/rudder_schema.md](docs/rudder_schema.md).
```

- [ ] **Step 3: `docs/rudder_schema.md`: document overview (§2)**

Replace the `ocxRU:SemiSpadeRudder` subtree in the §2 tree, from the `├── ocxRU:SemiSpadeRudder` line up to and
including `│   └── ocxRU:Nut *`, with:

```
├── ocxRU:SemiSpadeRudder            – the rudder model (geometry / scantlings), children in this order:
│   ├── ocxRU:RudderCoordinateSystem – local X/Y/Z reference planes
│   ├── ocxRU:RudderOutline          – rudder outline + rule corner points
│   ├── ocxRU:RudderHorn             – horn outline, height, material
│   ├── ocxRU:BladePlating           – governing plate field s × b
│   ├── ocxRU:ConeCoupling           – stock-to-rudder cone coupling
│   ├── ocxRU:PintleCoupling         – horn pintle coupling
│   ├── ocxRU:RudderBearing ×3       – Upper, Neck, HornPintle (each with a Bush)
│   ├── ocxRU:SolidPartConnection    – Stock (+ optional Pintle)
│   ├── ocxRU:RudderStock
│   └── any of: ocxRU:RudderPlate * / CastedPart * / Pintle * / Liner * / Nut *
```

- [ ] **Step 4: `docs/rudder_schema.md`: §5.1 content model**

In §5.1, replace the text from `Content: inherited` up to and including
`Parts of the same kind may be interleaved with others; collect them by element name.` with:

```markdown
Content: inherited `CustomProperties?`, `Description?`, then this **sequence**:

| Element                        | Occurs | Type / section | Description |
|--------------------------------|--------|----------------|-------------|
| `ocxRU:RudderCoordinateSystem` | 1      | [§5.3](#53-rudder-coordinate-system) | Local coordinate system. |
| `ocxRU:RudderOutline`          | 1      | [§5.6](#56-rule-calculation-data) | Rudder outline. |
| `ocxRU:RudderHorn`             | 1      | `RudderHorn_T` | Rudder horn. |
| `ocxRU:BladePlating`           | 1      | §5.6 | Governing plate field. |
| `ocxRU:ConeCoupling`           | 1      | §5.6 | Stock-to-rudder coupling. |
| `ocxRU:PintleCoupling`         | 1      | §5.6 | Horn pintle coupling. |
| `ocxRU:RudderBearing`          | 3      | §5.6 | One per `bearingPosition` (unique). |
| `ocxRU:SolidPartConnection`    | 1..2   | §5.6 | One per `position` (unique). |
| `ocxRU:RudderStock`            | 1      | `RudderStock_T` | Rudder stock. |
| choice of `ocxRU:RudderPlate`, `ocxRU:CastedPart`, `ocxRU:Pintle`, `ocxRU:Liner`, `ocxRU:Nut` | 0..* | [§5.4](#54-part-types) | Physical parts, in any order. |

Parts of the same kind may be interleaved with others; collect them by element name.
```

- [ ] **Step 5: `docs/rudder_schema.md`: §5.4 part types**

In the §5.4 table, replace the `ocxRU:RudderPlate`, `ocxRU:RudderStock` and `ocxRU:Pintle` rows with:

```markdown
| `ocxRU:RudderPlate`   | `RudderPlate_T`  | –                                     | `ocx:Thickness`, `ocxRU:SmallestUnsupportedWidth` 0..1, `ocxRU:GreatestUnsupportedWidth` 0..1 |
| `ocxRU:RudderStock`   | `RudderStock_T`  | –                                     | `ocx:Diameter` 0..1 (actual stock diameter dta), `ocxRU:BearingThickness` 0..1 |
| `ocxRU:Pintle`        | `Pintle_T`       | –                                     | `ocxRU:BearingThickness` 0..1 |
```

Replace `All own children are required (1..1).` with `Own children are required (1..1) unless marked 0..1.`

Replace the first bullet under `Notes:` (the one that starts `` `RudderStock` **nests** ``) with:

```markdown
- Liners are `Liner` parts directly under `SemiSpadeRudder`; use `rudderFunction` (`Stock Liner`, `Pintle Liner`)
  to tell them apart. `Bush` only appears inside `RudderBearing` ([§5.6](#56-rule-calculation-data)).
```

- [ ] **Step 6: `docs/rudder_schema.md`: §5.5 `BushAllowableSurfacePressure`**

In the §5.5 table, replace the `ocxRU:BushAllowableSurfacePressure` row with:

```markdown
| `ocxRU:BushAllowableSurfacePressure` | Allowable surface pressure of the bush, pa. |
```

Delete the blockquote that follows the table (from `> **\`BushAllowableSurfacePressure\`** has no declared type` up
to and including the `Text form` line).

- [ ] **Step 7: `docs/rudder_schema.md`: new §5.6**

Insert this subsection after §5.5 (before the `---` that ends section 5):

````markdown
### 5.6 Rule calculation data

These elements carry the design data needed by the rule calculation (e.g. the Nauticus Hull rudder plugin). They
reference the physical parts through `ocxRU:PartRef_T`: `localRef` (`xs:IDREF`, required) plus `ocx:GUIDRef`
(required). All quantities are `ocx:Quantity_T`. Attributes are **unqualified**. Design loads (bearing forces,
bending moments), calculation overrides and ship data (TSC, rule length, rule edition) are **not** in the schema.

| Element | Content (in order) | Attributes |
|---------|--------------------|------------|
| `RudderOutline` | `ocx:PolyLine3D` (closed, points X 0 Z in the rudder coordinate system); `RuleCornerIndices` (exactly 4 0-based point indices of the corners according to the rules) | – |
| `RudderHorn` (`EntityBase_T`: `id`, `ocx:GUIDRef`) | `HornOutline/ocx:PolyLine3D`; `HornHeight` d; `LambdaHeight` 0..1; `ocx:MaterialRef`; `ocx:ExternalGeometryRef` 0..1 | `twoConjugateSupport`, `oneSidedButtWeld` (boolean, default false) |
| `BladePlating` | `SmallestUnsupportedWidth` s; `GreatestUnsupportedWidth` b | – |
| `ConeCoupling` | `StockRef`; `HubRef` (CastedPart); `LargestDiameter` d0; `MeanDiameter` dm; `SmallestDiameter` du; `CouplingLength` l; `ConeLength` lc; `GudgeonOuterDiameter` da; `KeyMaterialRef` 0..1 | `coupling` (`Keyed` \| `SpecialArrangement`, required) |
| `PintleCoupling` | `PintleRef`; `HubRef` (CastedPart); d0; dm; du; l; da (same element names as above); `BearingToConeLength` la 0..1 | `oilInjection` (boolean, default false) |
| `RudderBearing` | `JournalRef` (RudderStock or Pintle); `Bush` | `bearingPosition` (`Upper` \| `Neck` \| `HornPintle`, required, unique) |
| `SolidPartConnection` | `HousingRef` (CastedPart); `PlateRef` (RudderPlate in way of the solid part); `SolidPartHeight` HE; `JournalDiameter` dc / dp; `HorizontalWebSpacing` SH; `VerticalWebSpacing` SV 0..1 | `position` (`Stock` \| `Pintle`, required, unique), `hasOpening` (boolean, default false) |

Rules that the schema cannot check (validate them in the application):

- `coupling="Keyed"` requires `KeyMaterialRef`, `oilInjection="true"` requires `BearingToConeLength`, and
  `twoConjugateSupport="true"` requires `LambdaHeight`.
- d0 > du for both couplings, and s ≤ b.
- A `SolidPartConnection` with `position="Stock"` must exist. For the pintle part, 0 < HE_pintle < HE_stock.
- `Upper` and `Neck` bearings reference the `RudderStock`; the `HornPintle` bearing references a `Pintle`.
  `HubRef` and `HousingRef` reference a `CastedPart`, and `PlateRef` references a `RudderPlate`. The XSD only checks
  that the `localRef` exists.
- `RuleCornerIndices` must be valid indices into the outline's `Point3D` list.
````

- [ ] **Step 8: `docs/rudder_schema.md`: §9.3, §10, §11**

- §9.3: replace `` `Rudder with flap` · `Single plate` `` with
  `` `Rudder with flap` · `Single plate` · `Profile with fish tail` ``.
- §10: add this row to the table, after the `ocx:MaterialRef` row:
  ``| `ocxRU:*Ref` (`PartRef_T`) in the rule calculation data | `localRef` | `RudderStock`, `Pintle`, `CastedPart`, `RudderPlate` | `id` |``
- §11, item 3: replace `` `heatTreatment`, `displayGrid`, `schemaVersion` are unqualified; `` with
  `` `heatTreatment`, `displayGrid`, `schemaVersion` and the attributes of the rule calculation data
  ([§5.6](#56-rule-calculation-data)) are unqualified; ``
- §11, item 4: replace ``(`RudderDocument`, `SemiSpadeRudder`,`` with ``(`RudderDocument`, the parts in `SemiSpadeRudder`,``.
- §11, item 6: replace the text after `**Liner/Bush placement:**` with
  `liners are direct children of ``SemiSpadeRudder``; bushes are only found in ``RudderBearing``.`
- §11, item 7: replace it with
  ``7. **Rule calculation data is required** — see [§5.6](#56-rule-calculation-data) for the rules the XSD cannot check.``
- §11, item 11: replace ``The schema permits documents with no `RudderStock`, several `RudderCoordinateSystem`s,`` with
  ``The schema permits documents with no material on a part, references to the wrong kind of part,``.

- [ ] **Step 9: `docs/rudder_schema.md`: §12 example and §12.1**

- In §12, replace the content of the ```` ```xml ```` code block with the exact content of
  `tests/data/semispade_minimal.3docx`. Replace the sentence `A minimal model that validates against schema 2.0.0:`
  with `A minimal model that validates against schema 2.0.0 (identical to ``tests/data/semispade_minimal.3docx``):`
- In §12.1, replace the last three lines of the Python block (`stock = …`, `stock_liner = …` and
  `stock_liner_length = …`) with:

```python
neck = rudder.find("ocxRU:RudderBearing[@bearingPosition='Neck']", NS)
journal = by_id[neck.find("ocxRU:JournalRef", NS).get("localRef")]  # the RudderStock
neck_bush_db = quantity(neck.find("ocxRU:Bush/ocxRU:InnerDiameter", NS))
corners = [int(i) for i in rudder.findtext("ocxRU:RudderOutline/ocxRU:RuleCornerIndices", namespaces=NS).split()]
```

- [ ] **Step 10: Check that the documentation example validates**

Run this script. It extracts the §12 XML block and validates it:

```powershell
@'
import re, tempfile
from pathlib import Path
from ocx_rudder.validate import validate
doc = Path("docs/rudder_schema.md").read_text(encoding="utf-8")
xml = re.search(r"## 12\. Complete example.*?```xml\n(.*?)```", doc, re.S).group(1)
assert xml.strip() == Path("tests/data/semispade_minimal.3docx").read_text(encoding="utf-8").strip()
f = Path(tempfile.gettempdir()) / "doc_example.3docx"; f.write_text(xml, encoding="utf-8")
print(validate(f)["valid"])
'@ | uv run python -
```

Expected output: `True`

- [ ] **Step 11: Update the CSV**

Run this script. It sets `InSchema` and `SchemaName` for the rows covered by the new elements and keeps the `;`
separator, quoting and the UTF-8 BOM:

```powershell
@'
import csv
from pathlib import Path
p = Path("RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv")
R = "SemiSpadeRudder/ocxRU:"
M = "/ocx:MaterialRef/@localRef -> RudderMaterials/*/ocx:YieldStress (+ @name, @ocxRU:grade)"
S = R + "SolidPartConnection[@position='{}']/ocxRU:"
B = R + "RudderBearing[@bearingPosition='{}']/ocxRU:"
CC, PC = R + "ConeCoupling/ocxRU:", R + "PintleCoupling/ocxRU:"
new = {
    "13": R + "RudderOutline/ocx:PolyLine3D + ocxRU:RuleCornerIndices",
    "14": R + "RudderHorn/ocxRU:HornOutline/ocx:PolyLine3D",
    "32": R + "BladePlating/ocxRU:SmallestUnsupportedWidth",
    "33": R + "BladePlating/ocxRU:GreatestUnsupportedWidth",
    "35": R + "SolidPartConnection[@position='Stock']/@hasOpening",
    "36": S.format("Stock") + "SolidPartHeight",
    "37": S.format("Stock") + "JournalDiameter",
    "39": S.format("Stock") + "PlateRef -> RudderPlate/ocx:Thickness",
    "40": S.format("Stock") + "VerticalWebSpacing",
    "41": S.format("Stock") + "HorizontalWebSpacing",
    "42": R + "SolidPartConnection[@position='Pintle']/@hasOpening",
    "43": S.format("Pintle") + "SolidPartHeight",
    "44": S.format("Pintle") + "JournalDiameter",
    "45": S.format("Pintle") + "PlateRef -> RudderPlate/ocx:Thickness",
    "46": S.format("Pintle") + "VerticalWebSpacing",
    "47": S.format("Pintle") + "HorizontalWebSpacing",
    "48": S.format("Stock") + "PlateRef -> RudderPlate" + M,
    "49": S.format("Stock") + "HousingRef -> CastedPart" + M,
    "50": S.format("Pintle") + "HousingRef -> CastedPart" + M,
    "51": R + "RudderHorn/ocxRU:HornHeight",
    "54": R + "RudderHorn/@twoConjugateSupport",
    "55": R + "RudderHorn/ocxRU:LambdaHeight",
    "57": R + "RudderHorn/@oneSidedButtWeld",
    "59": R + "RudderHorn" + M,
    "60": R + "ConeCoupling/@coupling (Keyed | SpecialArrangement)",
    "61": CC + "LargestDiameter",
    "62": CC + "MeanDiameter",
    "63": CC + "SmallestDiameter",
    "64": CC + "CouplingLength",
    "65": CC + "ConeLength",
    "66": CC + "GudgeonOuterDiameter",
    "68": R + "RudderStock/ocx:Diameter",
    "72": CC + "StockRef -> RudderStock" + M,
    "73": CC + "HubRef -> CastedPart" + M,
    "74": CC + "KeyMaterialRef/@localRef -> RudderMaterials/*/ocx:YieldStress (+ @name, @ocxRU:grade)",
    "75": R + "PintleCoupling/@oilInjection",
    "76": PC + "LargestDiameter",
    "77": PC + "MeanDiameter",
    "78": PC + "SmallestDiameter",
    "79": PC + "CouplingLength",
    "80": PC + "GudgeonOuterDiameter",
    "81": PC + "BearingToConeLength",
    "83": PC + "PintleRef -> Pintle" + M,
    "84": PC + "HubRef -> CastedPart" + M,
}
for pos, n in (("Neck", ("85", "87", "88", "89")), ("Upper", ("90", "92", "93", "94")), ("HornPintle", ("95", "97", "98", "99"))):
    pm, db, journal, bearing = n
    new[pm] = B.format(pos) + "Bush/ocxRU:BushAllowableSurfacePressure"
    new[db] = B.format(pos) + "Bush/ocxRU:InnerDiameter"
    new[journal] = B.format(pos) + "JournalRef -> " + ("Pintle" if pos == "HornPintle" else "RudderStock") + M
    new[bearing] = B.format(pos) + "Bush" + M
with p.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f, delimiter=";"))
fields = list(rows[0])
for row in rows:
    if row["No"] in new:
        row["InSchema"], row["SchemaName"] = "Yes", new[row["No"]]
    if row["No"] == "2":
        row["Remarks"] = "Gives coefficient K2."
with p.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, delimiter=";", quoting=csv.QUOTE_ALL)
    w.writeheader(); w.writerows(rows)
print(len(new), "rows updated")
'@ | uv run python -
```

Expected output: `56 rows updated`. Check the result with `git --no-pager diff --stat`. Only the CSV and
the files from Steps 1–9 may have changed.

Rows that stay `No` on purpose: 6–8, 15, 16, 18, 20–30, 38, 52, 53, 56, 58, 67, 69–71, 82, 86, 91, 96. These are
design loads, calculation overrides, ship data or section lists, which are out of scope.

- [ ] **Step 12: Commit**

Ask the user before staging `README.md`, `docs/rudder_schema.md` and `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv`,
because they contain the user's uncommitted work. If the user agrees:

```powershell
git add CHANGELOG.md README.md docs/rudder_schema.md RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv
git commit -m "Document the Nauticus rule calculation data in schema 2.0.0" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

Otherwise commit only `CHANGELOG.md` and leave the other files modified in the working tree.

---

### Task 5: Final verification

- [ ] **Step 1: Generate the data bindings**

Run: `uv run xsdata generate OCX_ext_rudder.xsd --config ocx_rudder/.xsdata.xml`

Expected: the run finishes without errors and creates `ocx_rudder/ocx_rudder_200/`. Warnings about absent types from
the remote OCX imports (`GUIDRef`, `Occurrence`, `UnitsML`, `Steel_T`, …) were already there before this change and
can be ignored.

Then check that the new classes exist:

```powershell
uv run python -c "from ocx_rudder.ocx_rudder_200 import RudderBearing, ConeCoupling, SolidPartConnection, RudderOutline, RudderHorn; print('ok')"
```

Expected: `ok`. The generated bindings are **not tracked** in git (`git ls-files ocx_rudder` lists no generated
module). Delete them afterwards: `Remove-Item -Recurse -Force ocx_rudder\ocx_rudder_200`.

- [ ] **Step 2: Lint and full test suite**

Run: `uv run ruff format --check . ; uv run ruff check . ; uv run pytest -v`

Expected: ruff reports no issues and all tests pass. If `ruff format --check` flags `tests/test_schema.py` or
`tests/test_cli.py`, run `uv run ruff format tests` and amend the corresponding commit.

- [ ] **Step 3: Confirm a clean state**

Run: `git --no-pager status --short`

Expected: no changes except files the user chose not to commit in Task 4, Step 12, and the user's pre-existing
untracked files (`img.png`, `img_1.png`).
