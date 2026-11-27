"""Read a classic Mac resource fork into a list of resources.

Used by scripts/build-flat-image.py; the format is documented in docs/wiki/re-tech.md.
"""

import struct


class Resource:
    def __init__(self, kind, number, data, name, attributes):
        self.kind = kind
        self.number = number
        self.data = data
        self.name = name
        self.attributes = attributes

    def __repr__(self):
        return f"<{self.kind} {self.number} {len(self.data)}B {self.name!r}>"


def read(path):
    with open(path, "rb") as handle:
        fork = handle.read()
    data_offset, map_offset, _, map_length = struct.unpack(">IIII", fork[:16])
    mapping = fork[map_offset:map_offset + map_length]
    type_list_offset, name_list_offset = struct.unpack(">HH", mapping[24:28])
    type_count = struct.unpack(">H", mapping[type_list_offset:type_list_offset + 2])[0]

    resources = []
    for index in range(type_count):
        entry = type_list_offset + 2 + index * 8
        kind, last, reference_offset = struct.unpack(">4sHH", mapping[entry:entry + 8])
        reference = type_list_offset + reference_offset
        for _ in range(last + 1):
            number, name_offset = struct.unpack(">hH", mapping[reference:reference + 4])
            attributes = mapping[reference + 4]
            offset = struct.unpack(">I", b"\0" + mapping[reference + 5:reference + 8])[0]
            name = None
            if name_offset != 0xFFFF:
                text = mapping[name_list_offset + name_offset:]
                name = text[1:1 + text[0]].decode("mac_roman")
            start = data_offset + offset
            length = struct.unpack(">I", fork[start:start + 4])[0]
            resources.append(
                Resource(kind.decode("mac_roman"), number,
                         fork[start + 4:start + 4 + length], name, attributes))
            reference += 12
    return resources
