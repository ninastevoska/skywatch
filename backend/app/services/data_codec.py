"""XML and JSON serialization of observation plans."""

import xml.etree.ElementTree as ET

from typing import Any

from app.schemas.data_exchange import (
    DataFormat,
    ObservationPlanDocument,
)


def add_xml_data(
    parent: ET.Element,
    data: dict[str, Any],
) -> None:
    """Convert dictionary fields into XML elements."""

    for key, value in data.items():

        if value is None:
            continue

        element = ET.SubElement(parent, key)

        if isinstance(value, dict):
            add_xml_data(element, value)
        else:
            element.text = str(value)


def serialize_xml(
    document: ObservationPlanDocument,
) -> bytes:
    """Serialize an observation plan document to XML."""

    root = ET.Element(
        "observation_plans",
        version=str(document.version),
    )

    for plan in document.plans:
        element = ET.SubElement(root, "plan")

        data = plan.model_dump(
            mode="json",
            exclude_none=True,
        )

        add_xml_data(element, data)

    ET.indent(root, space="    ")

    return ET.tostring(
        root,
        encoding="utf-8",
        xml_declaration=True,
    )


def serialize_document(
    document: ObservationPlanDocument,
    data_format: DataFormat,
) -> bytes:
    """Serialize a document using the selected format."""

    if data_format == DataFormat.XML:
        return serialize_xml(document)

    if data_format == DataFormat.JSON:
        return document.model_dump_json(
            indent=2
        ).encode("utf-8")

    raise ValueError("Unsupported data format.")