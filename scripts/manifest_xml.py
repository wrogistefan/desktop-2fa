"""Bounded manifest parsing with DTD rejection after XML encoding detection."""

import xml.etree.ElementTree as ET


class _ManifestBuilder(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        # Expat calls this after detecting the encoding, before the DTD subset.
        raise ValueError("Manifest XML must not declare DTDs or entities")


def parse_manifest(data: bytes) -> ET.Element:
    if len(data) > 1024 * 1024:
        raise ValueError("Manifest XML exceeds the size limit")
    return ET.fromstring(data, parser=ET.XMLParser(target=_ManifestBuilder()))
