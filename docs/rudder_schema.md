# OCX Rudder Extension Schema 2.0.0 — Developer Reference

This document describes the `OCX_ext_rudder.xsd` schema (version **2.0.0**). It is written for developers who need
to **read (parse) rudder models** exported as `RudderDocument` XML files (usually `*.3docx`).
It covers the document structure, every element and attribute, how references work, and the places where the
schema is more permissive than you might expect.

- [1. Namespaces and imports](#1-namespaces-and-imports)
- [2. Document overview](#2-document-overview)
- [3. Common building blocks (inherited from OCX)](#3-common-building-blocks-inherited-from-ocx)
- [4. Root element: RudderDocument](#4-root-element-rudderdocument)
- [5. SemiSpadeRudder and the rudder parts](#5-semispaderudder-and-the-rudder-parts)
- [6. GeneralRudderData](#6-generalrudderdata)
- [7. RudderMaterials](#7-ruddermaterials)
- [8. RudderView](#8-rudderview)
- [9. Enumerations](#9-enumerations)
- [10. Resolving references](#10-resolving-references)
- [11. Reader pitfalls and recommendations](#11-reader-pitfalls-and-recommendations)
- [12. Complete example](#12-complete-example)
- [13. Tooling](#13-tooling)

---

## 1. Namespaces and imports

| Prefix    | Namespace URI                                                                     | Content                                   |
|-----------|-----------------------------------------------------------------------------------|-------------------------------------------|
| `ocxRU`   | `https://3docx.org/fileadmin/ocx_schema/extension/rudder/V200/OCX_ext_rudder.xsd` | Rudder extension (this schema)            |
| `ocx`     | `https://3docx.org/fileadmin//ocx_schema//V320//OCX_Schema.xsd`                   | OCX schema 3.2.0 (imported)               |
| `unitsml` | `urn:oasis:names:tc:unitsml:schema:xsd:UnitsMLSchema_lite-0.9.18`                 | UnitsML lite 0.9.18 (imported)            |

> **Note:** the `ocx` namespace URI contains **double slashes** (`fileadmin//ocx_schema//V320//`). Match the URI
> exactly; do not normalize it. Always match on namespace URI, never on the prefix.

Schema settings that affect parsing:

- `elementFormDefault="qualified"` — all elements are namespace-qualified.
- `attributeFormDefault="unqualified"` — **local** attributes have no namespace (e.g. `id`, `name`, `localRef`,
  `NDT`, `heatTreatment`, `numericvalue`, `unit`).
- **Global** attributes are always qualified and carry a prefix, e.g. `ocx:GUIDRef`, `ocx:tightness`, `ocx:refType`,
  `ocxRU:rudderFunction`, `ocxRU:grade`, `ocxRU:rudderArrangement`. See the attribute tables below — the prefix
  shown is part of the attribute name.

To validate, the OCX 3.2.0 and UnitsML schemas are fetched from the `schemaLocation` URLs in the `xs:import`
statements.

---

## 2. Document overview

```
ocxRU:RudderDocument  (@schemaVersion="2.0.0")
├── ocx:Header                       – file metadata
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
├── ocxRU:GeneralRudderData          – speeds, ice class, main dimensions, arrangement, profile
├── ocxRU:RudderMaterials            – material catalogue (hull steels + forged/cast steels)
├── ocxRU:RudderView                 – grouping view rooted at the rudder
└── unitsml:UnitsML                  – unit definitions referenced by all quantities
```

Parts reference materials in `RudderMaterials` (by `id`), quantities reference units in `UnitsML` (by `xml:id`),
and the `RudderView` references the `SemiSpadeRudder` and its parts.

---

## 3. Common building blocks (inherited from OCX)

Most rudder types extend OCX base types. The inherited content always comes **first** in document order, before the
type's own children.

### 3.1 `ocx:DescriptionBase_T`

| Attribute | Type       | Use      | Description                         |
|-----------|------------|----------|-------------------------------------|
| `id`      | `xs:ID`    | required | Document-unique id, target of `localRef`. |
| `name`    | `xs:string`| optional | Human-readable name.                |

| Child (in order)        | Card. | Type                     |
|-------------------------|-------|--------------------------|
| `ocx:CustomProperties`  | 0..1  | `ocx:CustomProperties_T` |
| `ocx:Description`       | 0..1  | `xs:string`              |

Used by: `RudderCoordinateSystem_T`, `RudderView_T`, `ocx:MaterialCatalogue_T` (→ `RudderMaterials_T`).

### 3.2 `ocx:EntityBase_T` (extends `DescriptionBase_T`)

Adds a persistent GUID:

| Attribute     | Type       | Use      | Description |
|---------------|------------|----------|-------------|
| `ocx:GUIDRef` | `ocx:guid` | required | Globally unique id, pattern `[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}` (no braces). |

Used by: `SemiSpadeRudder_T`, `RudderPart_T` and all parts.

### 3.3 `ocx:Quantity_T` — physical values

Every numeric engineering value is a `Quantity_T` element with **no text content**:

| Attribute      | Type        | Use      | Description |
|----------------|-------------|----------|-------------|
| `numericvalue` | `xs:double` | required | The value. |
| `unit`         | `xs:IDREF`  | required | `xml:id` of a `unitsml:Unit` in the document's `unitsml:UnitsML`. |

```xml
<ocx:Thickness numericvalue="0.025" unit="uM"/>
```

Resolve `unit` through the `UnitsML` block (see [§10](#10-resolving-references)). Do not assume SI units.

### 3.4 `ocx:MaterialRef` (`ocx:MaterialRef_T`)

| Attribute     | Type       | Use      | Description |
|---------------|------------|----------|-------------|
| `localRef`    | `xs:IDREF` | required | `id` of a material in `RudderMaterials`. |
| `ocx:GUIDRef` | `ocx:guid` | optional | GUID of the material (if it has one). |
| `ocx:refType` | QName enum | required | Type of the referenced object; use `ocx:Material`. |

### 3.5 `ocx:ExternalGeometryRef` (`ocx:ExternalGeometryRef_T`)

| Attribute            | Type        | Use      | Description |
|----------------------|-------------|----------|-------------|
| `ocx:externalRef`    | `xs:string` | required | Path/URI of the external geometry file. |
| `ocx:geometryFormat` | enum        | required | `.igs`, `.jt` or `.stp`. |

### 3.6 `ocx:Header` (`ocx:Header_T`)

All attributes, no children: `time_stamp` (`xs:dateTime`), `name`, `author`, `originating_system`, `organization`,
`application_version` (all required, `xs:string`), and `documentation` (optional).

---

## 4. Root element: `RudderDocument`

`ocxRU:RudderDocument` — type `RudderDocument_T`.

| Attribute       | Type        | Use      | Description |
|-----------------|-------------|----------|-------------|
| `schemaVersion` | `xs:string` | required | **Fixed** to `2.0.0`. Check it before parsing; 1.x documents use a different namespace (`.../V1x0/...`) and can be converted with `ocx-rudder convert`. |

Content: an **unbounded choice** of the following elements, in any order and any number:

| Element                   | Type                    | Section |
|---------------------------|-------------------------|---------|
| `ocx:Header`              | `ocx:Header_T`          | [§3.6](#36-ocxheader-ocxheader_t) |
| `ocxRU:SemiSpadeRudder`   | `SemiSpadeRudder_T`     | [§5](#5-semispaderudder-and-the-rudder-parts) |
| `ocxRU:GeneralRudderData` | `GeneralRudderData_T`   | [§6](#6-generalrudderdata) |
| `ocxRU:RudderMaterials`   | `RudderMaterials_T`     | [§7](#7-ruddermaterials) |
| `ocxRU:RudderView`        | `RudderView_T`          | [§8](#8-rudderview) |
| `unitsml:UnitsML`         | `unitsml:UnitsMLType`   | [§10](#10-resolving-references) |

> The schema does **not** enforce that each appears exactly once, nor their order. A conforming document normally
> has one of each; a robust reader should iterate children by name rather than by position.

---

## 5. `SemiSpadeRudder` and the rudder parts

### 5.1 `ocxRU:SemiSpadeRudder` (`SemiSpadeRudder_T`, extends `ocx:EntityBase_T`)

The model-based definition of a semi-spade rudder.

Attributes: `id` (req.), `name` (opt.), `ocx:GUIDRef` (req.) — inherited.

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

### 5.2 Common part type: `RudderPart_T` (extends `ocx:EntityBase_T`)

All parts (`RudderPlate`, `CastedPart`, `RudderStock`, `Pintle`, `Liner`, `Bush`, `Nut`) extend `RudderPart_T`.

| Attribute              | Type                                   | Use      | Description |
|------------------------|----------------------------------------|----------|-------------|
| `id`                   | `xs:ID`                                | required | Local id. |
| `name`                 | `xs:string`                            | optional | Name. |
| `ocx:GUIDRef`          | `ocx:guid`                             | required | Persistent GUID. |
| `ocxRU:rudderFunction` | enum ([§9.1](#91-ocxrurudderfunction)) | required | Functional role of the part. |
| `ocx:tightness`        | enum: `NonTight`, `WaterTight`, `GasTight`, `Undefined` | required | Tightness. |

Content, in order:

1. `ocx:CustomProperties` 0..1, `ocx:Description` 0..1 (inherited)
2. A choice of **1 to 2** of `ocx:MaterialRef` / `ocx:ExternalGeometryRef` (any order)
3. The type-specific children listed below (a fixed sequence)

> The 1..2 choice is not "one of each": the schema also accepts two `MaterialRef`s, two `ExternalGeometryRef`s, or
> only one element. Normally a part has one `MaterialRef` and optionally one `ExternalGeometryRef`. Don't assume a
> part has a material.

### 5.3 Rudder coordinate system

`ocxRU:RudderCoordinateSystem` (`RudderCoordinateSystem_T`, extends `ocx:DescriptionBase_T`).

Defines the rudder's local reference planes. **Origin convention:** `X = 0` at the centre of the rudder stock,
`Z = 0` at the rudder base (bottom).

Content: inherited `CustomProperties?`, `Description?`, then a choice of 1..3 of:

| Element          | Content |
|------------------|---------|
| `ocx:XRefPlanes` | Attributes `isMainSystem?`, `isReversed?` (`xs:boolean`); children `ocx:RefPlane` 1..*, `ocx:DistanceToAP` 0..1. |
| `ocx:YRefPlanes` | Attribute `isMainSystem?`; children `ocx:RefPlane` 1..*. |
| `ocx:ZRefPlanes` | Attribute `isMainSystem?`; children `ocx:RefPlane` 1..*. |

`ocx:RefPlane` (`ocx:RefPlane_T`, extends `EntityBase_T`): attributes `id`, `name?`, `ocx:GUIDRef`,
`displayGrid` (`xs:boolean`, required); child `ocx:ReferenceLocation` (`Quantity_T`) — the plane position along
the axis.

### 5.4 Part types

| Element               | Type             | Own attributes                        | Own children (in this exact order) |
|-----------------------|------------------|---------------------------------------|------------------------------------|
| `ocxRU:RudderPlate`   | `RudderPlate_T`  | –                                     | `ocx:Thickness`, `ocxRU:SmallestUnsupportedWidth` 0..1, `ocxRU:GreatestUnsupportedWidth` 0..1 |
| `ocxRU:CastedPart`    | `CastedPart_T`   | `NDT` (opt., string), `heatTreatment` (opt., string) — **unqualified** | – |
| `ocxRU:RudderStock`   | `RudderStock_T`  | –                                     | `ocx:Diameter` 0..1 (actual stock diameter dta), `ocxRU:BearingThickness` 0..1 |
| `ocxRU:Pintle`        | `Pintle_T`       | –                                     | `ocxRU:BearingThickness` 0..1 |
| `ocxRU:Liner`         | `Liner_T`        | –                                     | `ocxRU:Length`, `ocxRU:OuterDiameter`, `ocxRU:InnerDiameter`, `ocx:Thickness` |
| `ocxRU:Bush`          | `Bush_T`         | –                                     | `ocxRU:OuterDiameter`, `ocxRU:InnerDiameter`, `ocxRU:Length`, `ocx:Thickness`, `ocxRU:BushAllowableSurfacePressure` |
| `ocxRU:Nut`           | `Nut_T`          | –                                     | `ocxRU:OuterDiameter`, `ocxRU:InnerDiameter` |

Own children are required (1..1) unless marked 0..1.

Notes:

- Liners are `Liner` parts directly under `SemiSpadeRudder`; use `rudderFunction` (`Stock Liner`, `Pintle Liner`)
  to tell them apart. `Bush` only appears inside `RudderBearing` ([§5.6](#56-rule-calculation-data)).
- `Liner` and `Bush` list the same values in **different orders**; read by element name, not position.
- `BearingThickness` on `RudderStock` is the **neck bearing** thickness; on `Pintle` it is the pintle bearing
  thickness.

### 5.5 Quantity elements used by parts

All are `ocx:Quantity_T` ([§3.3](#33-ocxquantity_t--physical-values)) unless stated otherwise.

| Element                              | Description |
|--------------------------------------|-------------|
| `ocx:Thickness`                      | Plate / liner / bush thickness. Note the **`ocx`** namespace. |
| `ocxRU:Length`                       | Length of the part (liner, bush). Note the **`ocxRU`** namespace (`ocx:Length` was removed in OCX 3.x). |
| `ocxRU:OuterDiameter`                | Outer diameter. |
| `ocxRU:InnerDiameter`                | Inner diameter. |
| `ocxRU:BearingThickness`             | Bearing thickness of the parent (pintle, stock). |
| `ocxRU:BushAllowableSurfacePressure` | Allowable surface pressure of the bush, pa. |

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

---

## 6. `GeneralRudderData`

`ocxRU:GeneralRudderData` (`GeneralRudderData_T`) — global design data. It is **not** an OCX entity: it has **no
`id`, `name` or GUID**.

| Attribute                 | Type                                         | Use      |
|---------------------------|----------------------------------------------|----------|
| `ocxRU:rudderArrangement` | enum ([§9.2](#92-ocxrurudderarrangement))     | required |
| `ocxRU:rudderProfileType` | enum ([§9.3](#93-ocxrurudderprofiletype))     | required |

Content: an **unbounded choice** (any order) of:

| Element                       | Type              | Description |
|-------------------------------|-------------------|-------------|
| `ocxRU:MaxServiceSpeedAhead`  | `Quantity_T`      | Maximum service speed ahead. |
| `ocxRU:MaxServiceSpeedAstern` | `Quantity_T`      | Maximum service speed astern. |
| `ocxRU:IceClass`              | `IceClass_T`      | Ice notation, see below. |
| `ocxRU:RudderDimensions`      | anonymous         | Main dimensions, see below. |

### 6.1 `ocxRU:IceClass` (`IceClass_T`)

| Attribute            | Type                                  | Use      |
|----------------------|---------------------------------------|----------|
| `ocxRU:iceNotation`  | enum ([§9.4](#94-ocxruicenotation))   | required |

Content: 0..2 of `ocxRU:MaxServiceSpeedAhead` / `ocxRU:MaxServiceSpeedAstern` — the service speeds applicable
**for the ice class**. Don't confuse them with the speeds directly under `GeneralRudderData`.

### 6.2 `ocxRU:RudderDimensions`

Unbounded choice of the following `Quantity_T` elements. All heights are measured **from the rudder base
(bottom)**, i.e. `Z = 0` of the rudder coordinate system.

| Element                       | Symbol | Description |
|-------------------------------|--------|-------------|
| `ocxRU:NeckBearingHeightHn`   | Hn     | Neck bearing height. |
| `ocxRU:UpperBearingHeightHu`  | Hu     | Upper bearing height. |
| `ocxRU:UpperCouplingHeightHc` | Hc     | Upper coupling height. |
| `ocxRU:HornPintleHeightHh`    | Hh     | Horn pintle height. |

None is mandatory individually, and repetition is not prevented — take the first occurrence of each.

---

## 7. `RudderMaterials`

`ocxRU:RudderMaterials` (`RudderMaterials_T`, extends `ocx:MaterialCatalogue_T`) — the material catalogue that
`ocx:MaterialRef/@localRef` points into.

Attributes: `id` (req.), `name` (opt.).

Content, in order:

1. `ocx:CustomProperties?`, `ocx:Description?`
2. **1..\*** `ocx:MetallicMaterial` substitutes — in practice `ocx:Steel` (or `ocx:Aluminium`). The head element
   `ocx:MetallicMaterial` is abstract and never appears itself. These are hull structural steels.
3. **1..\*** (unbounded choice) `ocxRU:ForgedMaterial` / `ocxRU:CastedMaterial`, in any order.

> Order matters here: all OCX hull materials come **before** the forged/cast rudder materials.

### 7.1 Material content

All materials share this content (from `ocx:MetallicMaterial_T`):

| Attribute     | Type       | Use      |
|---------------|------------|----------|
| `id`          | `xs:ID`    | required |
| `name`        | `xs:string`| **required** |
| `ocx:GUIDRef` | `ocx:guid` | optional |

| Child (in order)                  | Card. | Type          |
|-----------------------------------|-------|---------------|
| `ocx:CustomProperties`            | 0..1  |               |
| `ocx:Description`                 | 0..1  |               |
| `ocx:Density`                     | 1     | `Quantity_T`  |
| `ocx:YoungsModulus`               | 1     | `Quantity_T`  |
| `ocx:PoissonRatio`                | 1     | `Quantity_T`  |
| `ocx:ThermalExpansionCoefficient` | 0..1  | `Quantity_T`  |
| `ocx:YieldStress`                 | 1     | `Quantity_T`  |
| `ocx:UltimateStress`              | 1     | `Quantity_T`  |

The **grade** attribute differs by material kind:

| Element                 | Type                                   | Grade attribute | Grade values |
|-------------------------|----------------------------------------|-----------------|--------------|
| `ocx:Steel`             | `ocx:Steel_T`                          | `ocx:grade`     | OCX hull-steel enumeration (`A`, `B`, `D`, `AH`, `DH`, `EH`, …) |
| `ocxRU:ForgedMaterial`  | `ForgedMaterial_T` → `RudderMaterial_T` | `ocxRU:grade`   | Free text, e.g. `C48` |
| `ocxRU:CastedMaterial`  | `CastedMaterial_T` → `RudderMaterial_T` | `ocxRU:grade`   | Free text |

`RudderMaterial_T` is abstract and only used as a base type.

> Converted 1.x models may contain default `Density` / `UltimateStress` values added by the converter; these are
> marked by an XML comment inside the material element. A reader may want to report them.

### 7.2 `CharpyVData` (unused)

`ocxRU:CharpyVData` (`CharpyVData_T`, extends `ocx:Steel_T`) is declared as a global element but is **not
referenced** by any content model in this schema version. It cannot appear inside a valid `RudderDocument`;
readers can ignore it.

---

## 8. `RudderView`

`ocxRU:RudderView` (`RudderView_T`, extends `ocx:DescriptionBase_T`) groups the rudder parts. It replaces
`ocx:DesignView`, which requires a vessel reference since OCX 3.0.

Attributes: `id` (req.), `name` (opt.).

Content, in order:

1. `ocx:CustomProperties?`, `ocx:Description?`
2. `ocxRU:RudderRef` (1) — the rudder that is the root of the view.
3. **Either** 1..\* `ocx:OccurrenceGroup` **or** 1..\* `ocx:Occurrence` (not mixed at this level).

`ocxRU:RudderRef` (`RudderRef_T`, extends `ocx:ReferenceBase_T`):

| Attribute     | Type       | Use      | Description |
|---------------|------------|----------|-------------|
| `localRef`    | `xs:IDREF` | required | `id` of the `SemiSpadeRudder`. |
| `ocx:GUIDRef` | `ocx:guid` | required | `ocx:GUIDRef` of the `SemiSpadeRudder`. |

OCX occurrence structure (from OCX 3.2.0):

- `ocx:OccurrenceGroup` — attributes `id`, `name` (req.), `type?`; children `CustomProperties?`, then either
  1..\* `ocx:Occurrence` or 1..\* nested `ocx:OccurrenceGroup` (recursive).
- `ocx:Occurrence` — attributes `id`, `name` (req.), `type?`; children `CustomProperties?`, then 1..\*
  `ocx:StructureRef` substitutes (`ocx:PlateRef`, `ocx:BracketRef`, `ocx:PillarRef`, `ocx:StrStiffenerRef`, …),
  each with `localRef`, `ocx:GUIDRef` and `ocx:refType`. Rudder parts are referenced through these generic OCX
  reference elements (e.g. `ocx:PlateRef` with `ocx:refType="ocx:Plate"` pointing to a `RudderPlate`).

---

## 9. Enumerations

### 9.1 `ocxRU:rudderFunction`

On every rudder part. The expected value per part type is shown for guidance only — **the schema does not enforce
the pairing** (any value is valid on any part).

| Value               | Typically on |
|---------------------|--------------|
| `Lower Casting`     | `CastedPart` |
| `Upper Casting`     | `CastedPart` |
| `Bottom Casting`    | `CastedPart` |
| `Top Plate`         | `RudderPlate` |
| `Bottom Plate`      | `RudderPlate` |
| `Mid Top Plate`     | `RudderPlate` |
| `Rudder Nose`       | `RudderPlate` |
| `Plate to Solid`    | `RudderPlate` |
| `Outer Plate`       | `RudderPlate` |
| `Removable Plate`   | `RudderPlate` |
| `Tail`              | `RudderPlate` |
| `Vertical Plate`    | `RudderPlate` |
| `Upper Cover Plate` | `RudderPlate` |
| `Below Cover Plate` | `RudderPlate` |
| `Horizontal Plate`  | `RudderPlate` |
| `Sub Plate`         | `RudderPlate` |
| `Plate`             | `RudderPlate` |
| `Hole`              | `RudderPlate` |
| `Rudder Stock`      | `RudderStock` |
| `Nut`               | `Nut` |
| `Pintle`            | `Pintle` |
| `Pintle Liner`      | `Liner` |
| `Stock Liner`       | `Liner` |
| `Pintle Bush`       | `Bush` (in the `HornPintle` bearing) |
| `Stock Bush`        | `Bush` (in the `Upper` / `Neck` bearing) |

Values added in 2.0.0: `Plate`, `Bottom Casting`, `Rudder Stock`, `Nut`, `Pintle`, `Pintle Liner`, `Pintle Bush`,
`Stock Liner`, `Stock Bush`.

### 9.2 `ocxRU:rudderArrangement`

`Normal` · `Not in propeller slip stream` · `Behind fixed propeller nozzle`

### 9.3 `ocxRU:rudderProfileType`

`""` (empty string — profile not specified) · `Mixed profiles` · `Hollow profile` · `Flat-sided` ·
`NACA/Göttingen` · `Nozzle rudder` · `Rudder with flap` · `Single plate` · `Profile with fish tail`

> `NACA/Göttingen` contains a non-ASCII character (`ö`, U+00F6). Read the file with its declared encoding (UTF-8)
> and compare Unicode strings. 1.x models used `NACA`; the converter maps it to `NACA/Göttingen`.

### 9.4 `ocxRU:iceNotation`

`ICE (1A*F)` · `ICE (1A*)` · `ICE (1A)` · `ICE (1B)` · `ICE (1C)` · `ICE-C` · `NONE`

### 9.5 `ocx:tightness`

`NonTight` · `WaterTight` · `GasTight` · `Undefined`

---

## 10. Resolving references

There are three kinds of cross-references. Build lookup tables in a first pass, then resolve.

| From                                   | Attribute      | To                                              | Lookup key |
|----------------------------------------|----------------|-------------------------------------------------|------------|
| Any `Quantity_T` element               | `unit`         | `unitsml:UnitsML/unitsml:UnitSet/unitsml:Unit`  | `xml:id` (`{http://www.w3.org/XML/1998/namespace}id`) |
| `ocx:MaterialRef`                      | `localRef`     | `ocx:Steel` / `ocxRU:ForgedMaterial` / `ocxRU:CastedMaterial` | `id` |
| `ocxRU:*Ref` (`PartRef_T`) in the rule calculation data | `localRef` | `RudderStock`, `Pintle`, `CastedPart`, `RudderPlate` | `id` |
| `ocxRU:RudderRef`, `ocx:*Ref` in views | `localRef`     | `SemiSpadeRudder`, rudder parts                 | `id` |
| (same)                                 | `ocx:GUIDRef`  | Same target                                     | `ocx:GUIDRef` |

- `id` values are `xs:ID`, unique across the whole document (including `RefPlane`s, materials, views).
- `localRef` is the primary, schema-checked reference (`xs:IDREF`). `ocx:GUIDRef` on a reference is the persistent
  identity of the target and should match the target's own `ocx:GUIDRef`; prefer `GUIDRef` when merging data
  across files, `localRef` within a file.
- Schema validation guarantees that every `localRef`/`unit` matches *some* `id`/`xml:id` in the document, but
  **not** that it points to the right kind of element (e.g. a `MaterialRef` pointing to a plate is schema-valid).
  Check the target element type when resolving.
- A `unitsml:Unit` typically has `unitsml:UnitName` and `unitsml:UnitSymbol/@type` (e.g. `m`, `Pa`, `kg/m3`), but
  both are optional — some models contain empty units such as `<unitsml:Unit xml:id="uNonDimensional"/>`.
  Unit ids commonly used in OCX models: `uM` (metre), `uPascal`, `uKG_per_M3`, `uKnot`, … — but always resolve via
  the `UnitsML` block instead of hard-coding ids.

---

## 11. Reader pitfalls and recommendations

1. **Check the version first.** Verify the root is `{ocxRU}RudderDocument` and `@schemaVersion == "2.0.0"`.
   Reject or convert 1.x (`uv run ocx-rudder convert`).
2. **Match namespaces by URI**, including the double slashes in the `ocx` URI.
3. **Qualified vs. unqualified attributes:** `id`, `name`, `localRef`, `numericvalue`, `unit`, `NDT`,
   `heatTreatment`, `displayGrid`, `schemaVersion` and the attributes of the rule calculation data
   ([§5.6](#56-rule-calculation-data)) are unqualified; `GUIDRef`, `tightness`, `refType`, `grade`,
   `rudderFunction`, `rudderArrangement`, `rudderProfileType`, `iceNotation`, `externalRef`, `geometryFormat` are
   qualified (`ocx:` or `ocxRU:`).
4. **Don't rely on element order** where the schema uses choices (`RudderDocument`, the parts in `SemiSpadeRudder`,
   `GeneralRudderData`, `RudderDimensions`, the `MaterialRef`/`ExternalGeometryRef` pair). Look up children by
   qualified name.
5. **Two `Length`s and two `Thickness`es:** parts use `ocxRU:Length` but `ocx:Thickness`.
6. **Liner/Bush placement:** liners are direct children of `SemiSpadeRudder`; bushes are only found in `RudderBearing`.
7. **Rule calculation data is required** — see [§5.6](#56-rule-calculation-data) for the rules the XSD cannot check.
8. **Speeds appear in two places**: under `GeneralRudderData` and (ice-class specific) under `IceClass`.
9. **Grades:** `ocx:grade` (enumerated hull steels) on `ocx:Steel` vs. `ocxRU:grade` (free text) on forged/cast
   materials.
10. **Validate before reading** when the source is untrusted: `uv run ocx-rudder validate MODEL.3docx`.
11. **Cardinality is loose.** The schema permits documents with no material on a part, references to the wrong kind of part,
    etc. Decide which of these your application treats as an error.

---

## 12. Complete example

A minimal model that validates against schema 2.0.0 (identical to `tests/data/semispade_minimal.3docx`):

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
    <ocxRU:RudderHorn id="ID6" name="Rudder horn" twoConjugateSupport="true" oneSidedButtWeld="true" ocx:GUIDRef="12121212-2222-3333-4444-555555555555">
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
      <ocxRU:LambdaHeight numericvalue="1.1" unit="uM"/>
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
    <ocxRU:PintleCoupling oilInjection="true">
      <ocxRU:PintleRef localRef="ID15" ocx:GUIDRef="77777777-2222-3333-4444-555555555555"/>
      <ocxRU:HubRef localRef="ID17" ocx:GUIDRef="99999999-2222-3333-4444-555555555555"/>
      <ocxRU:LargestDiameter numericvalue="0.40" unit="uM"/>
      <ocxRU:MeanDiameter numericvalue="0.37" unit="uM"/>
      <ocxRU:SmallestDiameter numericvalue="0.34" unit="uM"/>
      <ocxRU:CouplingLength numericvalue="0.6" unit="uM"/>
      <ocxRU:GudgeonOuterDiameter numericvalue="0.65" unit="uM"/>
      <ocxRU:BearingToConeLength numericvalue="0.35" unit="uM"/>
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
    <ocxRU:SolidPartConnection position="Pintle" hasOpening="true">
      <ocxRU:HousingRef localRef="ID17" ocx:GUIDRef="99999999-2222-3333-4444-555555555555"/>
      <ocxRU:PlateRef localRef="ID19" ocx:GUIDRef="22222222-2222-3333-4444-555555555557"/>
      <ocxRU:SolidPartHeight numericvalue="4.55" unit="uM"/>
      <ocxRU:JournalDiameter numericvalue="0.40" unit="uM"/>
      <ocxRU:HorizontalWebSpacing numericvalue="0.6" unit="uM"/>
      <ocxRU:VerticalWebSpacing numericvalue="0.8" unit="uM"/>
    </ocxRU:SolidPartConnection>
    <ocxRU:RudderStock id="ID12" name="Stock" ocx:GUIDRef="44444444-2222-3333-4444-555555555555"
                       ocxRU:rudderFunction="Rudder Stock" ocx:tightness="NonTight">
      <ocx:MaterialRef localRef="ID52" ocx:refType="ocx:Material"/>
      <ocx:Diameter numericvalue="0.62" unit="uM"/>
      <ocxRU:BearingThickness numericvalue="0.04" unit="uM"/>
    </ocxRU:RudderStock>
    <ocxRU:RudderPlate id="ID10" name="Side plate SB" ocx:GUIDRef="22222222-2222-3333-4444-555555555555"
                       ocxRU:rudderFunction="Outer Plate" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
      <ocx:Thickness numericvalue="0.025" unit="uM"/>
      <ocxRU:SmallestUnsupportedWidth numericvalue="0.6" unit="uM"/>
      <ocxRU:GreatestUnsupportedWidth numericvalue="0.9" unit="uM"/>
    </ocxRU:RudderPlate>
    <ocxRU:RudderPlate id="ID18" name="Plate to stock housing" ocx:GUIDRef="22222222-2222-3333-4444-555555555556"
                       ocxRU:rudderFunction="Plate to Solid" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
      <ocx:Thickness numericvalue="0.026" unit="uM"/>
    </ocxRU:RudderPlate>
    <ocxRU:RudderPlate id="ID19" name="Plate to pintle housing" ocx:GUIDRef="22222222-2222-3333-4444-555555555557"
                       ocxRU:rudderFunction="Plate to Solid" ocx:tightness="WaterTight">
      <ocx:MaterialRef localRef="ID50" ocx:refType="ocx:Material"/>
      <ocx:Thickness numericvalue="0.024" unit="uM"/>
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

### 12.1 Reading sketch (Python / lxml)

```python
from lxml import etree

RU = "https://3docx.org/fileadmin/ocx_schema/extension/rudder/V200/OCX_ext_rudder.xsd"
OCX = "https://3docx.org/fileadmin//ocx_schema//V320//OCX_Schema.xsd"
UML = "urn:oasis:names:tc:unitsml:schema:xsd:UnitsMLSchema_lite-0.9.18"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
NS = {"ocxRU": RU, "ocx": OCX, "unitsml": UML}

root = etree.parse("model.3docx").getroot()
assert root.tag == f"{{{RU}}}RudderDocument" and root.get("schemaVersion") == "2.0.0"

by_id = {el.get("id"): el for el in root.iter() if el.get("id")}


def unit_symbol(unit):
    symbol = unit.find("unitsml:UnitSymbol", NS)  # optional in UnitsML
    return symbol.get("type") if symbol is not None else unit.get(XML_ID)


units = {u.get(XML_ID): unit_symbol(u) for u in root.iterfind(".//unitsml:Unit", NS)}


def quantity(el):
    return None if el is None else (float(el.get("numericvalue")), units.get(el.get("unit")))


rudder = root.find("ocxRU:SemiSpadeRudder", NS)
for plate in rudder.iterfind("ocxRU:RudderPlate", NS):
    ref = plate.find("ocx:MaterialRef", NS)
    material = by_id.get(ref.get("localRef")) if ref is not None else None
    print(
        plate.get("name"),
        plate.get(f"{{{RU}}}rudderFunction"),  # qualified attribute
        quantity(plate.find("ocx:Thickness", NS)),  # ocx: namespace
        material.get(f"{{{RU}}}grade") or material.get(f"{{{OCX}}}grade") if material is not None else None,
    )

neck = rudder.find("ocxRU:RudderBearing[@bearingPosition='Neck']", NS)
journal = by_id[neck.find("ocxRU:JournalRef", NS).get("localRef")]  # the RudderStock
neck_bush_db = quantity(neck.find("ocxRU:Bush/ocxRU:InnerDiameter", NS))
corners = [int(i) for i in rudder.findtext("ocxRU:RudderOutline/ocxRU:RuleCornerIndices", namespaces=NS).split()]
```

---

## 13. Tooling

- **Validation:** `uv run ocx-rudder validate MODEL.3docx` (exit code 0 = valid, 1 = invalid, 2 = cannot validate;
  writes `MODEL.validation.json`). The imported remote schemas are cached in the system temp folder
  (`ocx-rudder-schemas`).
- **Conversion from 1.x:** `uv run ocx-rudder convert MODEL.3docx [--validate]`. See the module docstring of
  `ocx_rudder/convert.py` and the [CHANGELOG](../CHANGELOG.md) for the 1.x → 2.0.0 differences.
- **Python data bindings:** `make generate` generates [xsdata](https://xsdata.readthedocs.io) dataclasses into
  `ocx_rudder/ocx_rudder_200` (settings in `ocx_rudder/.xsdata.xml`). They can be used instead of hand-written
  parsing, e.g. `xsdata.formats.dataclass.parsers.XmlParser().parse(path, RudderDocument)`.
