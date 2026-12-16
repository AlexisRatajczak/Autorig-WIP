# ====================================================================================================================
# CUSTOM ATTRIBUTES
# ====================================================================================================================
#
#   Format of the 'customAttributes' module setting: attributes defined by the user in the guide settings
#   (CustomAttributesWidget) and created by the build on the module attributes ctrl (Builder.create_custom_attributes).
#   Pure Python (no Qt / Maya): shared by the UI, the api and the builders.
#
#   Stored as a JSON string on the data node (dt string, copied by duplicate / mirror / guides export):
#
#       {
#           "separator": "CUSTOM",                      # channel box separator label ("" = no separator)
#           "attributes": [
#               {"name": "blink", "niceName": "Blink", "type": "float", "default": 0.0, "min": 0.0, "max": 1.0,
#                "enum": [], "keyable": true},
#               {"name": "mode", "type": "enum", "enum": ["Off", "Soft", "Hard"], "default": 0},
#               {"name": "offset", "type": "vector", "default": [0.0, 1.0, 0.0]},
#               {"name": "tint", "type": "color", "default": [1.0, 0.5, 0.0]},
#               {"name": "twist", "type": "angle", "default": 90.0, "min": -180.0, "max": 180.0},   # degrees
#               {"name": "label", "type": "string", "default": "left eye"},
#               {"name": "sepEyes", "niceName": "EYES", "type": "separator"},          # new separator
#               {"name": "lookAt", "type": "float"}                                     # shown under EYES
#           ]
#       }
#
#   'separator' (top) is the first separator, before every attribute. A 'separator' entry adds another one
#   at its place in the list (label: niceName, else the name in capitals; no value, never keyable).
#
#   Default value per type:
#       float / angle / distance    number (angle in degrees: converted for addAttr by the builder)
#       int                         integer
#       bool                        0 / 1
#       enum                        index of the default entry (an entry name is accepted and converted)
#       string                      text
#       vector / color              [x, y, z] / [r, g, b]
#
#   TYPES                           - type -> Maya attributeType / dataType
#   NUMERIC_TYPES, VECTOR_TYPES     - types with min / max, types with 3 values
#   sanitize_name(name)             - valid Maya attribute name (letters, digits, '_', not starting with a digit)
#   sanitize_enum(entries)          - list of enum entries (separate entries, ':' / '=' removed, no empty / duplicate)
#   default_value(kind)             - default value of a new attribute of a type
#   default_entry(name, kind)       - new attribute entry
#   default_separator(name, label)  - new separator entry
#   is_separator(entry), separator_label(entry) - separator entry / its channel box label
#   normalize_entry(entry)          - entry with every key, typed values (None for an unusable entry)
#   parse(value)                    - {"separator", "attributes"} from the stored string (or dict / list)
#   dump(separator, attributes)     - stored JSON string
#
# ====================================================================================================================

import json
import re


# Type (UI order) -> Maya attributeType ('string': dataType).
TYPES = {
    "float": "double",
    "int": "long",
    "bool": "bool",
    "enum": "enum",
    "angle": "doubleAngle",
    "distance": "doubleLinear",
    "vector": "double3",
    "color": "float3",
    "string": "string",
    "separator": "enum",
}

# Types with min / max.
NUMERIC_TYPES = ("float", "int", "angle", "distance")

# Types with 3 values.
VECTOR_TYPES = ("vector", "color")

# Not keyable in Maya (data attribute, never shown in the channel box).
DATA_TYPES = ("string",)

# New channel box separator (locked enum, attribute_utilities.add_separator): no value; label = niceName,
# else the name in capitals. The attributes after it are shown under it.
SEPARATOR_TYPE = "separator"

# Never keyable (Key column greyed).
NON_KEYABLE_TYPES = DATA_TYPES + (SEPARATOR_TYPE,)

DEFAULT_SEPARATOR = "CUSTOM"

DEFAULT_ENUM = ["Off", "On"]


def sanitize_name(name):
    """Valid Maya attribute name from 'name' ('' if nothing usable): letters, digits, '_', no leading digit."""

    name = re.sub(r"[^0-9a-zA-Z_]", "_", str(name or "").strip()).strip("_")

    if name and name[0].isdigit():
        name = f"_{name}"

    return name


def sanitize_enum(entries):

    """
    Enum entries as a list (each entry is separate): a list, or an old 'A:B:C' string. Each entry
    stripped, ':' and '=' removed (Maya enum separators), empty and duplicated entries dropped.
    """

    if isinstance(entries, str):
        entries = entries.split(":")

    result = []

    for entry in entries or []:

        entry = re.sub(r"[:=]", " ", str(entry or "")).strip()

        if entry and entry not in result:
            result.append(entry)

    return result


def default_value(kind):
    """Default value of a new attribute of type 'kind' (None for a separator)."""

    if kind == SEPARATOR_TYPE:
        return None

    if kind in VECTOR_TYPES:
        return [1.0, 1.0, 1.0] if kind == "color" else [0.0, 0.0, 0.0]

    if kind == "string":
        return ""

    if kind == "float" or kind in ("angle", "distance"):
        return 0.0

    return 0


def default_entry(name="customAttr", kind="float"):
    """New attribute entry (float 0..1 by default, keyable)."""

    entry = {"name": name, "type": kind, "default": default_value(kind)}

    if kind == "float":
        entry.update(min=0.0, max=1.0)

    if kind == "enum":
        entry["enum"] = list(DEFAULT_ENUM)

    return normalize_entry(entry)


def _number(value, cast):
    """'value' cast to int / float, None when empty or invalid."""

    if value is None:
        return None

    if isinstance(value, bool):
        return cast(value)

    if isinstance(value, str) and not value.strip():
        return None

    try:
        return cast(float(value))
    except (TypeError, ValueError):
        return None


def _vector(value, fallback):
    """[x, y, z] floats from a list / tuple / 'x y z' / 'x, y, z' string, else 'fallback'."""

    if isinstance(value, str):
        value = [part for part in re.split(r"[\s,;]+", value.strip()) if part]

    if isinstance(value, (list, tuple)) and len(value) == 1 and isinstance(value[0], (list, tuple)):
        value = value[0]

    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return list(fallback)

    result = [_number(component, float) for component in value]

    return [fallback[i] if component is None else component for i, component in enumerate(result)]


def _default(kind, value, minimum, maximum, enum_entries):

    """Default value of 'kind' from 'value' (see the module header), clamped in min / max."""

    if kind == SEPARATOR_TYPE:
        return None

    if kind in VECTOR_TYPES:
        return _vector(value, default_value(kind))

    if kind == "string":
        return "" if value is None else str(value)

    if kind == "enum":

        # Entry name -> its index.
        if isinstance(value, str) and value.strip() in enum_entries:
            return enum_entries.index(value.strip())

        index = _number(value, int)
        index = 0 if index is None else index

        return min(max(index, 0), len(enum_entries) - 1)

    if kind == "bool":
        if isinstance(value, str):
            return 1 if value.strip().lower() in ("1", "true", "on", "yes", "oui") else 0

        return 1 if value else 0

    cast = int if kind == "int" else float

    number = _number(value, cast)
    number = cast(0) if number is None else number

    if minimum is not None:
        number = max(number, minimum)

    if maximum is not None:
        number = min(number, maximum)

    return number


def normalize_entry(entry):

    """
    Entry with every key and typed values, or None without a usable name. Unknown type -> float,
    min / max kept only for the numeric types (swapped if reversed), default typed and clamped,
    enum entries as a separate list (Off / On when empty), string never keyable.
    """

    if not isinstance(entry, dict):
        return None

    name = sanitize_name(entry.get("name"))

    if not name:
        return None

    kind = entry.get("type") if entry.get("type") in TYPES else "float"
    cast = int if kind == "int" else float

    minimum = _number(entry.get("min"), cast) if kind in NUMERIC_TYPES else None
    maximum = _number(entry.get("max"), cast) if kind in NUMERIC_TYPES else None

    if minimum is not None and maximum is not None and minimum > maximum:
        minimum, maximum = maximum, minimum

    enum_entries = (sanitize_enum(entry.get("enum")) or list(DEFAULT_ENUM)) if kind == "enum" else []

    return {
        "name": name,
        "niceName": str(entry.get("niceName") or "").strip(),
        "type": kind,
        "default": _default(kind, entry.get("default"), minimum, maximum, enum_entries),
        "min": minimum,
        "max": maximum,
        "enum": enum_entries,
        "keyable": False if kind in NON_KEYABLE_TYPES else bool(entry.get("keyable", True)),
    }


def is_separator(entry):
    """True if the entry is a channel box separator (type 'separator')."""

    return bool(entry) and entry.get("type") == SEPARATOR_TYPE


def separator_label(entry, nice=True):

    """
    Channel box label of a separator entry: its niceName, else its name in capitals without a 'sep'
    prefix (sepMouth -> MOUTH). nice=False: the name label only (the automatic one).
    """

    if nice and str(entry.get("niceName") or "").strip():
        return str(entry["niceName"]).strip().upper()

    name = str(entry.get("name") or "").strip()

    if len(name) > 3 and name[:3].lower() == "sep":
        name = name[3:].lstrip("_")

    return name.upper()


def default_separator(name="sepCustom", label="CUSTOM"):
    """New separator entry."""

    return normalize_entry({"name": name, "niceName": label, "type": SEPARATOR_TYPE})


def parse(value):

    """
    {"separator": str, "attributes": [normalized entries]} from the stored value: JSON string, dict, or a
    plain list of entries. Invalid / empty -> default separator, no attribute. Duplicated names: first kept.
    """

    data = value

    if isinstance(value, str):
        try:
            data = json.loads(value) if value.strip() else {}
        except ValueError:
            data = {}

    if isinstance(data, list):
        data = {"attributes": data}

    if not isinstance(data, dict):
        data = {}

    separator = data.get("separator")
    separator = DEFAULT_SEPARATOR if separator is None else str(separator).strip()

    attributes = []
    used = set()

    for entry in data.get("attributes") or []:

        entry = normalize_entry(entry)

        if not entry or entry["name"] in used:
            continue

        used.add(entry["name"])
        attributes.append(entry)

    return {"separator": separator, "attributes": attributes}


def dump(separator, attributes):
    """Stored JSON string of a separator label and a list of entries (normalized, invalid ones dropped)."""

    data = parse({"separator": separator, "attributes": list(attributes or [])})

    return json.dumps(data, ensure_ascii=False)
