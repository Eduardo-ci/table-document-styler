import json

from defusedxml import ElementTree

from ..core.models import Document
from .base import decode
from .json_reader import structured


def node(element):
    return {
        "tag": element.tag,
        "attributes": element.attrib,
        "text": element.text,
        "tail": element.tail,
        "children": [node(child) for child in element],
    }


def records(root):
    children = list(root)
    if (
        children
        and len({child.tag for child in children}) == 1
        and not root.attrib
        and not (root.text or "").strip()
        and all(not (child.tail or "").strip() for child in children)
    ):
        result = []
        for item in children:
            row = {f"@{key}": value for key, value in item.attrib.items()}
            if (item.text or "").strip():
                row["#text"] = item.text
            if any((child.tail or "").strip() for child in item):
                row["#children"] = [node(child) for child in item]
            else:
                for child in item:
                    value = node(child) if len(child) or child.attrib else child.text
                    row.setdefault(child.tag, []).append(value)
            result.append(
                {
                    key: (value[0] if len(value) == 1 else value)
                    if isinstance(value, list) and key != "#children"
                    else value
                    for key, value in row.items()
                }
            )
        if any(result):
            return result, children[0].tag
    return [{"XML": json.dumps(node(root), ensure_ascii=False)}], root.tag


def read(path, options):
    data = path.read_bytes()
    root = ElementTree.fromstring(
        decode(data, options.encoding) if options.encoding else data, forbid_dtd=True
    )
    rows, name = records(root)
    return Document([structured(rows, name)])
