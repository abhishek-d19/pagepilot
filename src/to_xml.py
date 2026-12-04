"""Export structured Chapter JSON to InDesign-ready UTF-8 XML."""

import xml.etree.ElementTree as ET
from pathlib import Path

from src.schema import Chapter


def export_xml(
    chapter: Chapter,
    out_path: Path = Path("data/xml/chapter.xml"),
) -> Path:
    """Convert a Chapter model to clean, well-formed XML for InDesign import."""
    root = ET.Element("chapter", title=chapter.title, subject=chapter.subject)

    for item in chapter.items:
        if item.type == "theory":
            node = ET.SubElement(root, "theory", id=item.item_id, topic=item.topic)
            ET.SubElement(node, "stem").text = item.stem
            for fig in item.figures:
                ET.SubElement(node, "figure").text = fig
        else:
            attrs = {"id": item.item_id, "topic": item.topic}
            if item.difficulty:
                attrs["difficulty"] = item.difficulty
            node = ET.SubElement(root, "question", **attrs)

            if item.number is not None:
                ET.SubElement(node, "number").text = str(item.number)
            ET.SubElement(node, "stem").text = item.stem

            if item.options:
                for label in sorted(item.options.keys()):
                    ET.SubElement(node, "option", label=label).text = item.options[label]

            if item.correct_answer:
                ET.SubElement(node, "answer").text = item.correct_answer
            if item.solution:
                ET.SubElement(node, "solution").text = item.solution
            for fig in item.figures:
                ET.SubElement(node, "figure").text = fig

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    print(f"[to_xml] Exported XML -> {out_path}")
    return out_path
