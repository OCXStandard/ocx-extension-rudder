#  Copyright (c) 2023. OCX Consortium https://3docx.org. See the LICENSE
"""Convert a rudder model from schema version 1.x (OCX 2.8.6) to 2.0.0 (OCX 3.2.0).

Use the CLI: ``ocx-rudder convert INPUT.3docx [-o OUTPUT.3docx]``. Changes applied:

- Namespaces, ``schemaVersion`` and ``refType`` prefixes are updated; braces are stripped from GUIDs.
- References get the ``localRef`` (IDREF) required by OCX 3.x.
- ``XGrid``/``YGrid``/``ZGrid`` spacing groups are expanded to ``X/Y/ZRefPlanes``.
- ``ocx:Material`` becomes ``ocx:Steel``; missing ``Density`` / ``UltimateStress`` get documented defaults.
- Forged/cast material grades move from ``ocx:grade`` to ``ocxRU:grade``.
- ``ocx:DesignView`` becomes ``ocxRU:RudderView``; ``ocx:Length`` in rudder parts becomes ``ocxRU:Length``.
"""

import re
import uuid
from pathlib import Path

from lxml import etree

SCHEMA_VERSION = "2.0.0"
OCX_RU = "https://3docx.org/fileadmin/ocx_schema/extension/rudder/V200/OCX_ext_rudder.xsd"
OCX = "https://3docx.org/fileadmin//ocx_schema//V320//OCX_Schema.xsd"
UNITSML = "urn:oasis:names:tc:unitsml:schema:xsd:UnitsMLSchema_lite-0.9.18"
XML = "http://www.w3.org/XML/1998/namespace"
OLD_OCX_RU = re.compile(r"/extension/rudder/V1\d+/OCX_ext_rudder\.xsd$")
OLD_OCX = re.compile(r"/V2\d+[^/]*/+OCX_Schema\.xsd$")

# Defaults for steel properties that are mandatory in OCX 3.x but absent in 1.x models.
DENSITY = ("7850.0", "uKG_per_M3")
# Rule minimum tensile strength [Pa] per material grade.
ULTIMATE_STRESS = {"B": "400000000.0", "C48": "480000000.0"}
STEEL_CHILDREN = [
    "Density",
    "YoungsModulus",
    "PoissonRatio",
    "ThermalExpansionCoefficient",
    "YieldStress",
    "UltimateStress",
]
STEEL_REQUIRED = {"YoungsModulus", "PoissonRatio", "YieldStress"}
PROFILE_TYPES = {"NACA": "NACA/Göttingen"}
STRUCTURE_REFS = {"Plate": "PlateRef", "Bracket": "BracketRef", "Pillar": "PillarRef", "Stiffener": "StrStiffenerRef"}


class ConversionError(Exception):
    """The model cannot be converted."""


def q(ns: str, name: str) -> str:
    return f"{{{ns}}}{name}"


GUID_REF = q(OCX, "GUIDRef")
REF_TYPE = q(OCX, "refType")


class Converter:
    def __init__(self, root: etree._Element):
        self.root = root
        self.ids = {el.get("id") for el in root.iter() if el.get("id")}
        self.next_id = max((int(i[2:]) for i in self.ids if re.fullmatch(r"ID\d+", i)), default=0) + 1
        self.by_guid: dict[str, etree._Element] = {}

    def new_id(self) -> str:
        while f"ID{self.next_id}" in self.ids:
            self.next_id += 1
        new = f"ID{self.next_id}"
        self.ids.add(new)
        return new

    def target(self, guid: str) -> etree._Element:
        if guid not in self.by_guid:
            raise ConversionError(f"Reference to unknown GUID {guid}")
        return self.by_guid[guid]

    def run(self) -> None:
        self.rename_namespaces()
        version = self.root.get("schemaVersion", "")
        if self.root.tag != q(OCX_RU, "RudderDocument") or not version.startswith("1."):
            raise ConversionError(f"Not a rudder 1.x document: <{self.root.tag}> schemaVersion={version!r}")
        self.root.set("schemaVersion", SCHEMA_VERSION)
        self.normalize_references()
        self.convert_design_views()
        self.convert_grids()
        self.convert_materials()
        self.convert_lengths()
        self.set_local_refs()
        for el in self.root.iter(q(OCX_RU, "GeneralRudderData")):
            attr = q(OCX_RU, "rudderProfileType")
            el.set(attr, PROFILE_TYPES.get(el.get(attr), el.get(attr)))
        # Rebuild the root so the document uses the conventional prefixes instead of lxml's ns0/ns1.
        root = etree.Element(self.root.tag, self.root.attrib, nsmap={"ocxRU": OCX_RU, "ocx": OCX, "unitsml": UNITSML})
        root.extend(self.root)
        etree.cleanup_namespaces(root)
        etree.indent(root, space="    ")
        self.root = root

    def rename_namespaces(self) -> None:
        def new_ns(uri):
            if uri and OLD_OCX_RU.search(uri):
                return OCX_RU
            if uri and OLD_OCX.search(uri):
                return OCX
            return uri

        for el in self.root.iter(etree.Element):
            name = etree.QName(el)
            if name.namespace:
                el.tag = q(new_ns(name.namespace), name.localname)
            for attr in list(el.attrib):
                name = etree.QName(attr)
                if name.namespace and new_ns(name.namespace) != name.namespace:
                    el.set(q(new_ns(name.namespace), name.localname), el.attrib.pop(attr))

    def normalize_references(self) -> None:
        for el in self.root.iter(etree.Element):
            if el.get(GUID_REF):
                el.set(GUID_REF, el.get(GUID_REF).strip("{}"))
            if el.get(REF_TYPE):
                el.set(REF_TYPE, "ocx:" + el.get(REF_TYPE).split(":")[-1])
            elif el.get("id") and el.get(GUID_REF):
                self.by_guid[el.get(GUID_REF)] = el

    def convert_design_views(self) -> None:
        for view in list(self.root.iter(q(OCX, "DesignView"))):
            root_ref = view.find(q(OCX, "RootRef"))
            if root_ref is None:
                raise ConversionError("DesignView without RootRef")
            new = etree.Element(q(OCX_RU, "RudderView"), {k: v for k, v in view.attrib.items() if k in ("id", "name")})
            guid = root_ref.get(GUID_REF)
            etree.SubElement(new, q(OCX_RU, "RudderRef"), {"localRef": self.target(guid).get("id"), GUID_REF: guid})
            for child in view:
                if child.tag in (q(OCX, "OccurrenceGroup"), q(OCX, "Occurrence")):
                    new.append(self.convert_occurrence(child))
                elif child is not root_ref:
                    raise ConversionError(f"Unsupported DesignView child <{child.tag}>")
            view.getparent().replace(view, new)

    def convert_occurrence(self, el: etree._Element) -> etree._Element:
        if el.tag == q(OCX, "OccurrenceGroup"):
            for child in list(el):
                el.replace(child, self.convert_occurrence(child))
            return el
        guid, ref_type = el.get(GUID_REF), el.get(REF_TYPE).split(":")[-1]
        if ref_type not in STRUCTURE_REFS:
            raise ConversionError(f"Unsupported Occurrence refType {ref_type!r}")
        target = self.target(guid)
        occurrence = etree.Element(q(OCX, "Occurrence"), id=self.new_id(), name=target.get("name") or guid)
        etree.SubElement(
            occurrence,
            q(OCX, STRUCTURE_REFS[ref_type]),
            {"localRef": target.get("id"), GUID_REF: guid, REF_TYPE: f"ocx:{ref_type}"},
        )
        return occurrence

    def convert_grids(self) -> None:
        for axis in "XYZ":
            for grid in list(self.root.iter(q(OCX, f"{axis}Grid"))):
                owner = next((a.get(GUID_REF) for a in grid.iterancestors() if a.get(GUID_REF)), "")
                planes = etree.Element(q(OCX, f"{axis}RefPlanes"))
                for attr in ("isMainSystem", "isReversed") if axis == "X" else ("isMainSystem",):
                    if grid.get(attr) is not None:
                        planes.set(attr, grid.get(attr))
                distance = None
                for child in grid:
                    local = etree.QName(child).localname
                    if local == "DistanceToAP" and axis == "X":
                        distance = child
                    elif local == f"{axis}SpacingGroup":
                        self.expand_spacing_group(child, planes, axis, owner)
                    else:
                        raise ConversionError(f"Unsupported {axis}Grid child <{local}>")
                if distance is not None:
                    planes.append(distance)
                grid.getparent().replace(grid, planes)

    def expand_spacing_group(self, group, planes, axis: str, owner: str) -> None:
        position, spacing = group.find(q(OCX, "GridPosition")), group.find(q(OCX, "Spacing"))
        if position.get("unit") != spacing.get("unit"):
            raise ConversionError(f"{axis}SpacingGroup with mixed units")
        first, start, step = (
            int(group.get("firstGridNumber")),
            float(position.get("numericvalue")),
            float(spacing.get("numericvalue")),
        )
        for i in range(int(group.get("count"))):
            number = first + i
            guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{owner}/{axis}{number}")).upper()
            plane = etree.SubElement(
                planes,
                q(OCX, "RefPlane"),
                {"id": self.new_id(), "name": f"{axis}{number}", "displayGrid": "true", GUID_REF: guid},
            )
            location = repr(round(start + i * step, 9))
            etree.SubElement(plane, q(OCX, "ReferenceLocation"), numericvalue=location, unit=position.get("unit"))

    def convert_materials(self) -> None:
        added_density = False
        for catalogue in self.root.iter(q(OCX_RU, "RudderMaterials")):
            # OCX 3.x MaterialCatalogue_T requires its MetallicMaterial items before the rudder materials.
            for mat in sorted(catalogue, key=lambda c: c.tag != q(OCX, "Material")):
                catalogue.append(mat)
        for mat in list(self.root.iter(q(OCX, "Material"), q(OCX_RU, "CastedMaterial"), q(OCX_RU, "ForgedMaterial"))):
            if mat.tag == q(OCX, "Material"):
                mat.tag = q(OCX, "Steel")
            elif mat.get(q(OCX, "grade")) is not None:
                # Rudder forged/cast grades (e.g. C48) are not in the OCX 3.x hull steel grade list.
                mat.set(q(OCX_RU, "grade"), mat.attrib.pop(q(OCX, "grade")))
            grade = mat.get(q(OCX, "grade"), mat.get(q(OCX_RU, "grade")))
            children = {etree.QName(c).localname: c for c in mat if isinstance(c.tag, str)}
            if unknown := set(children) - set(STEEL_CHILDREN):
                raise ConversionError(f"Material {mat.get('name')!r}: unsupported children {sorted(unknown)}")
            if missing := STEEL_REQUIRED - set(children):
                raise ConversionError(f"Material {mat.get('name')!r}: missing {sorted(missing)}")
            defaults = []
            if "Density" not in children:
                children["Density"] = etree.Element(q(OCX, "Density"), numericvalue=DENSITY[0], unit=DENSITY[1])
                defaults.append(f"Density={DENSITY[0]} {DENSITY[1]}")
                added_density = True
            if "UltimateStress" not in children:
                if grade not in ULTIMATE_STRESS:
                    raise ConversionError(
                        f"Material {mat.get('name')!r}: no default UltimateStress for grade {grade!r}"
                    )
                children["UltimateStress"] = etree.Element(
                    q(OCX, "UltimateStress"), numericvalue=ULTIMATE_STRESS[grade], unit="uPascal"
                )
                defaults.append(f"UltimateStress={ULTIMATE_STRESS[grade]} uPascal (rule minimum for grade {grade})")
            for child in list(mat):
                mat.remove(child)
            if defaults:
                mat.append(
                    etree.Comment(f" Converted to {SCHEMA_VERSION}, default values added: {'; '.join(defaults)} ")
                )
            mat.extend(children[name] for name in STEEL_CHILDREN if name in children)
        if added_density:
            self.ensure_unit(DENSITY[1], "kilogram per cubic meter", "kg/m3")

    def ensure_unit(self, unit_id: str, name: str, symbol: str) -> None:
        if unit_id in self.ids or any(u.get(q(XML, "id")) == unit_id for u in self.root.iter(q(UNITSML, "Unit"))):
            return
        unit_set = self.root.find(f".//{q(UNITSML, 'UnitSet')}")
        if unit_set is None:
            raise ConversionError(f"No UnitsML UnitSet to add the unit {unit_id!r} to")
        unit = etree.SubElement(unit_set, q(UNITSML, "Unit"), {q(XML, "id"): unit_id})
        etree.SubElement(unit, q(UNITSML, "UnitName"), {q(XML, "lang"): "en-us"}).text = name
        etree.SubElement(unit, q(UNITSML, "UnitSymbol"), type=symbol)

    def convert_lengths(self) -> None:
        for length in self.root.iter(q(OCX, "Length")):
            if etree.QName(length.getparent()).namespace == OCX_RU:
                length.tag = q(OCX_RU, "Length")

    def set_local_refs(self) -> None:
        for el in self.root.iter(etree.Element):
            if el.get(REF_TYPE) and el.get("localRef") is None:
                el.set("localRef", self.target(el.get(GUID_REF)).get("id"))


def convert(source: Path) -> etree._ElementTree:
    """Convert a rudder 1.x model and return the 2.0.0 document."""
    tree = etree.parse(str(source), etree.XMLParser(remove_blank_text=True))
    converter = Converter(tree.getroot())
    converter.run()
    return etree.ElementTree(converter.root)
