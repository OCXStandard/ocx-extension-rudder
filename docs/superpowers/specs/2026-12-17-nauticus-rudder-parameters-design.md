# Rudder schema extension for the Nauticus Hull rudder calculation — design

Date: 2026-12-17
Status: approved design, awaiting spec review

## Goal

Extend the unpublished rudder schema 2.0.0 so that a semi-spade rudder document carries all the **design data** that
the Nauticus Hull rudder plugin (semi-spade) needs. The basis is the gap analysis in `nauticus_rudder_interface.md`
and `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv`. CSV rows are referenced as `#n` below.

## Scope

In scope:

- Geometry: rudder outline, horn, cone coupling, horn pintle coupling, connections with solid parts, plate field widths.
- Bearings: data for the upper, neck and horn pintle bearings (bushes).
- Part roles: which casting is the stock housing, which is the pintle housing and which is the hub.

Out of scope. The importer takes these from Nauticus Ship Data, user input or rule defaults:

- Design loads: bearing forces and bending moments (#20–24, #27–29, #53, #56, #69, #70, #82, #86, #91, #96).
- Calculation overrides, switches and extra check sections: alpha, K2 astern, friction coefficients,
  `StockMbInputFlag`, `B1AccordingRules` and the additional section lists (#6–8, #25, #26, #30, #38, #52, #58, #67, #71).
- Ship data: TSC, rule length and rule edition (#15, #16, #18).

Rows already covered by schema 2.0.0 and unchanged: #1–5, #9–12, #17, #19, #31 (via `RudderStock/MaterialRef`), #34, #100–107.

## Versioning

Schema 2.0.0 has never been published, so it is changed **in place** and the version stays 2.0.0. Backward-incompatible
changes to 2.0.0 are allowed. Every change is recorded in `CHANGELOG.md`. Neither this schema nor the OCX schema uses
`SchemaChange` annotations, so none are added.

## Approach: functional layer referencing parts

The physical parts (`RudderPlate`, `CastedPart`, `RudderStock`, `Pintle`, `Liner`, `Nut`) keep their geometry
(`ExternalGeometryRef`) and material. New **functional elements** under `SemiSpadeRudder` carry the rule-relevant
data and reference the physical parts. This lets one casting serve several roles, for example stock housing and hub,
without duplicating data. Each functional element maps to one plugin view.

Two alternatives were rejected:

- Adding the data directly to the physical parts. Stock data would be scattered across parts, and the roles would
  still need references.
- A flat design-data block beside `GeneralRudderData`. The data would be disconnected from the parts and would
  duplicate them.

## Conventions

- Every new numeric value is an `ocx:Quantity_T` (value plus unit), like the existing `RudderDimensions`.
- Every new part reference has the type `ocxRU:PartRef_T`, which follows the existing `RudderRef_T` pattern. It
  extends `ocx:ReferenceBase_T`, with a required `localRef` (`xs:IDREF`, so the XSD checks integrity) and a required
  `ocx:GUIDRef`.
- New attributes (`bearingPosition`, `position`, `coupling`, `oilInjection`, `hasOpening`, `twoConjugateSupport`,
  `oneSidedButtWeld`) are local and therefore **unqualified**, like the existing `NDT` and `heatTreatment`.
- Coordinates are in the rudder coordinate system (`RudderCoordinateSystem`): X = 0 at the stock centre and Z = 0 at
  the rudder base. Outline points lie in the plane Y = 0.
- New functional elements are **required** (`minOccurs="1"`) unless stated otherwise.

## Schema changes

### 1. `SemiSpadeRudder_T`

The content model changes from an unbounded `xs:choice` to an `xs:sequence`, so that the XSD can enforce the
required elements. The order is:

| Child                                   | Occurs        | Note                                 |
|-----------------------------------------|---------------|--------------------------------------|
| `RudderCoordinateSystem`                | 1             | existing                             |
| `RudderOutline`                         | 1             | new                                  |
| `RudderHorn`                            | 1             | new                                  |
| `BladePlating`                          | 1             | new                                  |
| `ConeCoupling`                          | 1             | new                                  |
| `PintleCoupling`                        | 1             | new                                  |
| `RudderBearing`                         | 3             | new, one per `bearingPosition`       |
| `SolidPartConnection`                   | 1..2          | new, `Stock` and optionally `Pintle` |
| `RudderStock`                           | 1             | existing, changed (see 9)            |
| choice of `RudderPlate`, `CastedPart`, `Pintle`, `Liner`, `Nut` | 0..unbounded | existing physical parts |

Identity constraints on `SemiSpadeRudder`:

- `xs:unique` on `RudderBearing/@bearingPosition`.
- `xs:unique` on `SolidPartConnection/@position`.

### 2. `RudderOutline` (#13)

```
ocxRU:RudderOutline
  ocx:PolyLine3D isClosed="true"    points (X, 0, Z); at least 3 distinct points
  ocxRU:RuleCornerIndices           xs:list of xs:nonNegativeInteger, length = 4
```

`RuleCornerIndices` holds 0-based indices into the `Point3D` list of the polyline. They mark the four
"corner acc. rules" points. Indices are used instead of repeating the points, which avoids floating-point matching.

### 3. `RudderHorn` (#14, #51, #54, #55, #57, #59)

```
ocxRU:RudderHorn  (extends ocx:EntityBase_T)
  ocxRU:HornOutline        contains ocx:PolyLine3D isClosed="true", points (X, 0, Z)
  ocxRU:HornHeight         Quantity, d
  ocxRU:LambdaHeight       Quantity, lambda; minOccurs=0, required when @twoConjugateSupport="true"
  ocx:MaterialRef          to a material in RudderMaterials (hull steel via ocx:MetallicMaterial is allowed)
  ocx:ExternalGeometryRef  minOccurs=0
  @twoConjugateSupport     xs:boolean, default false   (#54)
  @oneSidedButtWeld        xs:boolean, default false   (#57; one-side welded butt joints, root not accessible)
```

`twoConjugateSupport`, lambda and the butt-weld condition describe the structure as designed. They are not
calculation options, so they count as geometry and are in scope.

### 4. `BladePlating` (#32, #33) and `RudderPlate_T`

```
ocxRU:BladePlating
  ocxRU:SmallestUnsupportedWidth   Quantity, s (governing)
  ocxRU:GreatestUnsupportedWidth   Quantity, b (governing)
```

`RudderPlate_T` gets the same two elements as **optional** per-plate values, for future per-plate checks. The
importer uses the blade-level pair.

### 5. `ConeCoupling`: rudder stock to rudder (#60–66, #72–74)

```
ocxRU:ConeCoupling
  ocxRU:StockRef               -> RudderStock          (stock/pintle material, #72)
  ocxRU:HubRef                 -> CastedPart           (hub material, #73)
  ocxRU:LargestDiameter        Quantity, d0
  ocxRU:MeanDiameter           Quantity, dm (at l/2)
  ocxRU:SmallestDiameter       Quantity, du
  ocxRU:CouplingLength         Quantity, l
  ocxRU:ConeLength             Quantity, lc
  ocxRU:GudgeonOuterDiameter   Quantity, da
  ocxRU:KeyMaterialRef         -> material; minOccurs=0, required when @coupling="Keyed" (#74)
  @coupling                    enum: "Keyed" | "SpecialArrangement"; required (#60)
```

The actual stock diameter dta (#68) is an optional `ocx:Diameter` on `RudderStock` (see 9).

### 6. `PintleCoupling`: horn pintle (#75–81, #83, #84)

```
ocxRU:PintleCoupling
  ocxRU:PintleRef              -> Pintle               (#83)
  ocxRU:HubRef                 -> CastedPart           (#84)
  ocxRU:LargestDiameter        d0
  ocxRU:MeanDiameter           dm
  ocxRU:SmallestDiameter       du
  ocxRU:CouplingLength         l
  ocxRU:GudgeonOuterDiameter   da
  ocxRU:BearingToConeLength    la; minOccurs=0, required when @oilInjection="true" (#81)
  @oilInjection                xs:boolean, default false (#75)
```

### 7. `RudderBearing` (#85, #87–90, #92–95, #97–99)

```
ocxRU:RudderBearing
  ocxRU:JournalRef      -> RudderStock (Upper, Neck) or Pintle (HornPintle); journal material (#88, #93, #98)
  ocxRU:Bush            existing Bush_T: InnerDiameter db, OuterDiameter, Length, Thickness,
                        BushAllowableSurfacePressure pa, MaterialRef = bearing material (#89, #94, #99)
  @bearingPosition      enum: "Upper" | "Neck" | "HornPintle"; required
```

`BushAllowableSurfacePressure` currently has no type. It gets the type `ocx:Quantity_T`.

### 8. `SolidPartConnection` (#35–37, #39–50)

```
ocxRU:SolidPartConnection
  ocxRU:HousingRef            -> CastedPart (stock housing #49 / pintle housing #50)
  ocxRU:PlateRef              -> RudderPlate in way of the solid part (thickness #39/#45, material #48)
  ocxRU:SolidPartHeight       Quantity, HE (#36/#43)
  ocxRU:JournalDiameter       Quantity, dc for Stock (#37) / dp for Pintle (#44)
  ocxRU:HorizontalWebSpacing  Quantity, SH (#41/#47)
  ocxRU:VerticalWebSpacing    Quantity, SV; minOccurs=0 (#40/#46)
  @position                   enum: "Stock" | "Pintle"; required
  @hasOpening                 xs:boolean, default false (#35/#42)
```

`PlateRef` resolves a current ambiguity: today the stock part and the pintle part both take their thickness from the
same set of "Plate to Solid" plates.

### 9. Changes to existing types

- `RudderStock_T`:
  - Remove the required sequence `Liner`, `Bush`, `BearingThickness`. Liners stay as separate `Liner` parts, and
    bushes move to `RudderBearing/Bush`.
  - Add an optional `ocx:Diameter` for the actual stock diameter dta (#68).
  - Add an optional `BearingThickness`.
- `Pintle_T`: `BearingThickness` becomes optional.
- `rudderProfileType`: add the enumeration value `Profile with fish tail` (#2).

### Constraints that XSD 1.0 cannot express (documented only)

- `@coupling="Keyed"` requires `KeyMaterialRef`, `@oilInjection="true"` requires `BearingToConeLength`, and
  `@twoConjugateSupport="true"` requires `LambdaHeight`.
- d0 > du for both couplings, and s ≤ b.
- `SolidPartConnection[@position="Stock"]` must be present. The pintle part's HE must satisfy
  0 < HE_pintle < HE_stock.
- A `RudderBearing` at position `Upper` or `Neck` references a `RudderStock`. A `HornPintle` bearing references a
  `Pintle`.

The XSD does enforce exactly one `RudderBearing` per position, through the count of 3 combined with the uniqueness
constraint.

## Tooling and documentation

- Regenerate the xsdata bindings with `make generate`.
- `ocx-rudder convert` (1.x → 2.0.0) stays unchanged. Its output will no longer validate, because the new required
  data cannot be derived from 1.x models. The README will say that the authoring tool, or a person editing the file,
  must add this data. `tests/test_cli.py::test_convert_example_model_is_valid` is changed to expect an invalid result.
- Add a hand-written minimal model, `tests/data/semispade_minimal.3docx`, that contains all the new elements. It lives
  under `tests/` because `example-models/` is gitignored. The same XML replaces the complete example in
  `docs/rudder_schema.md` §12.
- Update `docs/rudder_schema.md`, `CHANGELOG.md`, and the `InSchema` and `SchemaName` columns of
  `RudderPlugin_SemiSpade_inputs_vs_3DOCX.csv`.

## Testing

In `tests/test_schema.py`:

- The minimal model `tests/data/semispade_minimal.3docx` validates against the schema.
- These negative cases fail validation: 3 instead of 4 `RuleCornerIndices`, a duplicate `bearingPosition`, and a
  dangling `HubRef/@localRef`.

## Success criteria

- Every in-scope CSV row (geometry, bearings, part roles) maps to exactly one schema path in sections 2–9.
- The schema is valid XSD 1.0, the bindings generate, and `make test` and `make lint` pass.
