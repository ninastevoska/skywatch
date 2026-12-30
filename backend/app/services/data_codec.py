"""XML and JSON serialization of observation plans."""

import re
import xml.etree.ElementTree as ET

from typing import Any

from app.schemas.data_exchange import (
    DataFormat,
    ObservationPlanDocument,
)


INVALID_XML_CHARACTERS = re.compile(
    r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]"
)


class InvalidXMLDataError(Exception):
    """Data contains characters not permitted in XML 1.0."""


def validate_xml_text(value: str) -> None:
    """Ensure that text contains only valid XML 1.0 characters."""

    if INVALID_XML_CHARACTERS.search(value):
        raise InvalidXMLDataError(
            "Data contains invalid XML characters."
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
            text = str(value)

            validate_xml_text(text)

            element.text = text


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