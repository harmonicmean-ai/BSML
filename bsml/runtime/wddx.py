"""WDDX/JSON serialization for BSML.

ColdFusion's WDDX (Web Distributed Data eXchange) is an XML-based
serialization format. For modern use, we also support JSON as the
default serialization method.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from datetime import datetime, date
from typing import Any

from bsml.runtime.cf_array import CFArray
from bsml.runtime.cf_struct import CFStruct
from bsml.runtime.type_coercion import cf_to_string


def serialize_wddx(value: Any) -> str:
    """Serialize a CF value to WDDX XML format."""
    root: ET.Element = ET.Element("wddxPacket", version="1.0")
    header: ET.Element = ET.SubElement(root, "header")
    data: ET.Element = ET.SubElement(root, "data")
    _serialize_element(data, value)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def _serialize_element(parent: ET.Element, value: Any) -> None:
    """Recursively serialize a value into an XML element."""
    if value is None:
        el: ET.Element = ET.SubElement(parent, "null")
    elif isinstance(value, bool):
        el = ET.SubElement(parent, "boolean", value="true" if value else "false")
    elif isinstance(value, (int, float)):
        el = ET.SubElement(parent, "number")
        el.text = str(value)
    elif isinstance(value, str):
        el = ET.SubElement(parent, "string")
        el.text = value
    elif isinstance(value, (datetime, date)):
        el = ET.SubElement(parent, "dateTime")
        if isinstance(value, datetime):
            el.text = value.isoformat()
        else:
            el.text = value.isoformat()
    elif isinstance(value, (CFStruct, dict)):
        el = ET.SubElement(parent, "struct")
        items = value.items() if isinstance(value, dict) else value.items()
        for k, v in items:
            var_el: ET.Element = ET.SubElement(el, "var", name=str(k))
            _serialize_element(var_el, v)
    elif isinstance(value, (CFArray, list)):
        items_list = list(value) if isinstance(value, CFArray) else value
        el = ET.SubElement(parent, "array", length=str(len(items_list)))
        for item in items_list:
            _serialize_element(el, item)
    elif isinstance(value, (bytes, bytearray)):
        import base64
        el = ET.SubElement(parent, "binary", encoding="base64")
        el.text = base64.b64encode(value).decode("ascii")
    else:
        el = ET.SubElement(parent, "string")
        el.text = cf_to_string(value)


def deserialize_wddx(xml_str: str) -> Any:
    """Deserialize a WDDX XML string into CF values."""
    root: ET.Element = ET.fromstring(xml_str)
    data: ET.Element | None = root.find("data")
    if data is None or len(data) == 0:
        return ""
    return _deserialize_element(data[0])


def _deserialize_element(el: ET.Element) -> Any:
    """Recursively deserialize an XML element."""
    tag: str = el.tag

    if tag == "null":
        return None
    elif tag == "boolean":
        return el.get("value", "false").lower() == "true"
    elif tag == "number":
        text: str = el.text or "0"
        if "." in text:
            return float(text)
        return int(text)
    elif tag == "string":
        return el.text or ""
    elif tag == "dateTime":
        return datetime.fromisoformat(el.text or "")
    elif tag == "struct":
        result: CFStruct = CFStruct()
        for var_el in el.findall("var"):
            name: str = var_el.get("name", "")
            if len(var_el) > 0:
                result[name] = _deserialize_element(var_el[0])
        return result
    elif tag == "array":
        arr: CFArray = CFArray()
        for child in el:
            arr.append(_deserialize_element(child))
        return arr
    elif tag == "binary":
        import base64
        return base64.b64decode(el.text or "")
    else:
        return el.text or ""


def cf_serialize_json(value: Any) -> str:
    """CF SerializeJSON - serialize a CF value to JSON."""
    return json.dumps(_convert_to_json(value))


def cf_deserialize_json(json_str: str) -> Any:
    """CF DeserializeJSON - deserialize a JSON string to CF values."""
    return _convert_from_json(json.loads(json_str))


def _convert_to_json(value: Any) -> Any:
    """Convert CF values to JSON-serializable Python objects."""
    if isinstance(value, CFStruct):
        return {k: _convert_to_json(v) for k, v in value.items()}
    if isinstance(value, CFArray):
        return [_convert_to_json(item) for item in value]
    if isinstance(value, dict):
        return {k: _convert_to_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_convert_to_json(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray)):
        import base64
        return base64.b64encode(value).decode("ascii")
    return value


def _convert_from_json(value: Any) -> Any:
    """Convert JSON-parsed values to CF types."""
    if isinstance(value, dict):
        result: CFStruct = CFStruct()
        for k, v in value.items():
            result[k] = _convert_from_json(v)
        return result
    if isinstance(value, list):
        return CFArray([_convert_from_json(item) for item in value])
    return value
