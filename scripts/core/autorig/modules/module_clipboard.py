# ====================================================================================================================
# MODULE CLIPBOARD
# ====================================================================================================================
#
#   Copy the settings of a module and paste them on one or several other modules (Rig tab outliner: right click
#   > Copy Settings / Paste Settings). Every attribute shown in the module guide settings is copied, except the
#   'General' section (name, side, index, module type, guide names) and the hidden ones (structure messages,
#   pivot guides...). Pasted only on the attributes that exist on the target module (shown in its own settings,
#   same Maya type); the others are reported.
#
#       copy_settings(data_node, sections)      - store the settings of a module (all, or only some sections:
#                                                 Build, Shape, Space Switch...) in the clipboard, returns them
#       paste_settings(data_nodes, clipboard)   - paste the clipboard on modules, returns {data node: report}
#       get_clipboard(), clear_clipboard(), has_clipboard(), clipboard_label()
#       copyable_attributes(data_node)          - [attr] copied / pasted for a module (its schema)
#       copyable_sections(data_node)            - [(section, label, [attr])] of those attributes, panel order
#                                                 (attributes without section: OTHER_SECTION)
#
#   Values: numbers / bools / strings as is, enums by NAME (pasted by name, else by index), vectors and matrices,
#   message attributes as their connected nodes. A message to a guide of the SOURCE module is remapped to the
#   guide at the same position on the target (ex: attributesHost on its own 2nd guide -> the target 2nd guide).
#   After a paste, the target module instance gets settings_pasted([pasted attrs]) when it defines it (ex:
#   correctiveBase: corrective guides shown / hidden).
#
# ====================================================================================================================

import maya.cmds as cmds

from . import registry
from . import ui_schema
from ... import log

from importlib import reload

reload(ui_schema)


# Sections never copied.
EXCLUDED_SECTIONS = ("General",)

# Never copied, whatever the schema says (module identity / wiring).
EXCLUDED_ATTRIBUTES = ("baseName", "side", "index", "moduleType", "parent", "rigData", "rootGuide", "guides")

# Key / label of the attributes declared without a section.
OTHER_SECTION = "Other"

# {"source": data node, "moduleType": str, "guides": [source guides], "sections": [labels] (None = all),
#  "values": {attr: {...}}}, kept across reload.
_CLIPBOARD = globals().get("_CLIPBOARD") or {}


# ======================================================
# SCHEMA
# ======================================================

def _module_type(data_node):

    if not cmds.attributeQuery("moduleType", node=data_node, exists=True):
        return None

    return cmds.getAttr(f"{data_node}.moduleType", asString=True)


def _schema(data_node):
    """Merged schema of the module of 'data_node' ({} when unknown)."""

    module_dir = registry.list_module_types().get(_module_type(data_node))

    return (ui_schema.load_ui_settings(module_dir) or {}) if module_dir else {}


def copyable_attributes(data_node):

    """
    Attributes of 'data_node' copied / pasted: shown in its settings (schema, not hidden), outside the
    General section, existing on the node. Schema order.
    """

    if not data_node or not cmds.objExists(data_node):
        return []

    attributes = []

    for attr, spec in ui_schema.ordered_attributes(_schema(data_node)):

        if attr in EXCLUDED_ATTRIBUTES or spec.get("section") in EXCLUDED_SECTIONS:
            continue

        if cmds.attributeQuery(attr, node=data_node, exists=True):
            attributes.append(attr)

    return attributes


def copyable_sections(data_node):

    """
    [(section key, label, [attr])] of the copyable attributes, in the order of the settings panel (schema
    'sections' order, then the sections only named by attributes, then OTHER_SECTION). Empty sections left out.
    """

    if not data_node or not cmds.objExists(data_node):
        return []

    schema = _schema(data_node)
    specs = schema.get("attributes", {})

    grouped = {}

    for attr in copyable_attributes(data_node):
        grouped.setdefault(specs.get(attr, {}).get("section") or OTHER_SECTION, []).append(attr)

    order = [key for key, _ in ui_schema.ordered_sections(schema)]
    order += [key for key in grouped if key not in order and key != OTHER_SECTION]
    order.append(OTHER_SECTION)

    sections = schema.get("sections", {})

    return [
        (key, (sections.get(key) or {}).get("label") or key, grouped[key])
        for key in order if grouped.get(key)
    ]


def _guides(data_node):
    """Module guides in chain order (root first)."""

    if not cmds.attributeQuery("guides", node=data_node, exists=True):
        return []

    return cmds.listConnections(f"{data_node}.guides", source=True, destination=False) or []


# ======================================================
# COPY
# ======================================================

def _read(data_node, attr):

    """{"type", "value"} of one attribute (enum: its name + index, message: its connected nodes)."""

    plug = f"{data_node}.{attr}"
    attr_type = cmds.getAttr(plug, type=True)

    if attr_type == "message":

        if cmds.attributeQuery(attr, node=data_node, multi=True):
            sources = []

            for index in cmds.getAttr(plug, multiIndices=True) or []:
                sources += cmds.listConnections(f"{plug}[{index}]", source=True, destination=False) or []

            return {"type": attr_type, "multi": True, "value": sources}

        return {"type": attr_type, "multi": False, "value": cmds.listConnections(plug, source=True, destination=False) or []}

    if attr_type == "enum":
        return {"type": attr_type, "value": cmds.getAttr(plug), "name": cmds.getAttr(plug, asString=True)}

    value = cmds.getAttr(plug)

    # Compound (double3...) / matrix: getAttr returns [(x, y, z)].
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], (list, tuple)):
        value = list(value[0])

    return {"type": attr_type, "value": value}


def copy_settings(data_node, sections=None):

    """
    Store the settings of the module 'data_node' in the clipboard: every copyable attribute, or only those of
    'sections' (section keys or labels of copyable_sections, ex: ["Build", "Shape"]). Replaces the clipboard.
    Returns it.
    """

    if not data_node or not cmds.objExists(data_node):
        raise ValueError(f"Module introuvable : {data_node}")

    if sections:
        wanted = set(sections)
        chosen = [(key, label, attrs) for key, label, attrs in copyable_sections(data_node) if key in wanted or label in wanted]

        if not chosen:
            raise ValueError(f"Aucune section {', '.join(sections)} à copier sur '{data_node}'.")

        attributes = [attr for _, _, attrs in chosen for attr in attrs]
        labels = [label for _, label, _ in chosen]
    else:
        attributes = copyable_attributes(data_node)
        labels = None

    values = {}

    for attr in attributes:

        try:
            values[attr] = _read(data_node, attr)
        except Exception as error:
            log.warning(f"Copy Settings : '{data_node}.{attr}' ignoré ({error}).")

    _CLIPBOARD.clear()
    _CLIPBOARD.update({
        "source": data_node,
        "moduleType": _module_type(data_node),
        "guides": _guides(data_node),
        "sections": labels,
        "values": values,
    })

    log.success(f"Copy Settings : {len(values)} attribut(s) copié(s) depuis '{data_node}' ({clipboard_label()}).")

    return get_clipboard()


def clipboard_label():
    """Short text of what the clipboard holds: 'tout' or its section labels ('' when empty)."""

    if not has_clipboard():
        return ""

    sections = _CLIPBOARD.get("sections")

    return ", ".join(sections) if sections else "tout"


def get_clipboard():
    """Copy of the clipboard ({} when empty)."""

    return {key: (dict(value) if isinstance(value, dict) else list(value) if isinstance(value, list) else value)
            for key, value in _CLIPBOARD.items()}


def has_clipboard():
    return bool(_CLIPBOARD.get("values"))


def clear_clipboard():
    _CLIPBOARD.clear()


# ======================================================
# PASTE
# ======================================================

def _remap(nodes, source_guides, target_guides):
    """Guides of the source module -> the target guide at the same position (kept when the target has fewer)."""

    result = []

    for node in nodes:

        if node in source_guides:
            index = source_guides.index(node)
            node = target_guides[index] if index < len(target_guides) else node

        if cmds.objExists(node):
            result.append(node)

    return result


def _write(data_node, attr, copied, source_guides, target_guides):

    """Set one attribute from its copied value. Raises on a type mismatch / impossible value."""

    plug = f"{data_node}.{attr}"
    attr_type = cmds.getAttr(plug, type=True)

    if attr_type != copied["type"]:
        raise TypeError(f"type {attr_type} différent de {copied['type']}")

    if attr_type == "message":

        nodes = _remap(copied["value"], source_guides, target_guides)
        multi = cmds.attributeQuery(attr, node=data_node, multi=True)

        connections = cmds.listConnections(plug, source=True, destination=False, plugs=True, connections=True) or []

        for own, source in zip(connections[::2], connections[1::2]):
            cmds.disconnectAttr(source, own)

        if multi:
            for index in cmds.getAttr(plug, multiIndices=True) or []:
                cmds.removeMultiInstance(f"{plug}[{index}]", b=True)

        for index, node in enumerate(nodes if multi else nodes[:1]):
            cmds.connectAttr(f"{node}.message", f"{plug}[{index}]" if multi else plug, force=True)

        return

    value = copied["value"]

    if attr_type == "enum":

        names = (cmds.attributeQuery(attr, node=data_node, listEnum=True) or [""])[0].split(":")
        names = [name.split("=")[0] for name in names]

        value = names.index(copied["name"]) if copied.get("name") in names else value

        if not 0 <= int(value) < len(names):
            raise ValueError(f"entrée '{copied.get('name')}' absente de l'enum")

        cmds.setAttr(plug, int(value))

    elif attr_type == "string":
        cmds.setAttr(plug, value or "", type="string")

    elif attr_type in ("double3", "float3", "long3", "short3", "double2", "float2", "long2"):
        cmds.setAttr(plug, *value, type=attr_type)

    elif attr_type in ("matrix", "fltMatrix"):
        cmds.setAttr(plug, value, type="matrix")

    else:
        cmds.setAttr(plug, value)


def paste_settings(data_nodes, clipboard=None):

    """
    Paste the clipboard (copy_settings, or 'clipboard') on every module of 'data_nodes' (the source itself
    skipped). Only the copied attributes that the target shows too (copyable_attributes) are written; the
    locked ones are unlocked, then the module locks are restored. Returns {data node: {"pasted": [attr],
    "missing": [attr not on the target], "errors": {attr: reason}}}.
    """

    clipboard = clipboard or _CLIPBOARD
    values = clipboard.get("values") or {}

    if not values:
        raise ValueError("Rien à coller : utilise d'abord Copy Settings sur un module.")

    reports = {}

    for data_node in data_nodes:

        if not data_node or not cmds.objExists(data_node) or data_node == clipboard.get("source"):
            continue

        instance = registry.load_guide(data_node)
        allowed = set(copyable_attributes(data_node))
        target_guides = _guides(data_node)

        report = {"pasted": [], "missing": [], "errors": {}}

        for attr, copied in values.items():

            if attr not in allowed:
                report["missing"].append(attr)
                continue

            try:
                cmds.setAttr(f"{data_node}.{attr}", lock=False)
                _write(data_node, attr, copied, clipboard.get("guides") or [], target_guides)
                report["pasted"].append(attr)
            except Exception as error:
                report["errors"][attr] = str(error)

        # Module locks back ('lock' of its ATTRIBUTES), then its reaction to the pasted values (ex: correctives).
        if instance:

            instance.lock_attributes()

            if report["pasted"] and hasattr(instance, "settings_pasted"):
                try:
                    instance.settings_pasted(list(report["pasted"]))
                except Exception as error:
                    report["errors"]["settings_pasted"] = str(error)

        reports[data_node] = report

        text = f"Paste Settings : {len(report['pasted'])} attribut(s) collé(s) sur '{data_node}'"

        if report["missing"]:
            text += f", {len(report['missing'])} absent(s) du module"

        if report["errors"]:
            log.warning(f"{text}, {len(report['errors'])} en erreur : " + ", ".join(
                f"{attr} ({reason})" for attr, reason in report["errors"].items()
            ))
        else:
            log.success(text + ".")

    return reports
