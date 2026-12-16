# ====================================================================================================================
# CHECK UTILITIES
# ====================================================================================================================
#
#   Scene checks run before the build (PreBuild phase of the Build tab). Every check returns a list of issues:
#   {"message": text, "nodes": [nodes / components]} (empty list = OK).
#
#   GUIDES      check_guides(rig_datas)                 - rig data, modules, guides, attributes, names, parents
#   GEO         check_geo(categories, scope)            - modeling_checks (same settings as the Modeling Checker)
#               GEO_CATEGORIES                          - categories of the modeling checks
#   SCENE       check_scene()                           - unknown nodes / plugins, namespaces, references, layers
#   REPORT      issues_text(issues, limit)              - one line per issue
#               issue_nodes(issues)                     - every node of the issues (to select them)
#
# ====================================================================================================================

import os

import maya.cmds as cmds

from . import guide_utilities as guideU
from . import geo_utilities as geoU
from . import settings_utilities as settingsU

from importlib import reload

reload(guideU)
reload(geoU)
reload(settingsU)


MODELING_SETTINGS_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "config", "mode_settings.json")
)
MODELING_APP_NAME = "modeling_checker"
MODELING_ENV_VAR = "MODELING_CHECKER_SETTINGS"

GEO_CATEGORIES = ("Naming", "Mesh", "UV", "Material", "Color")
DEFAULT_GEO_CATEGORIES = ("Mesh", "UV")


def _issue(message, nodes=None):
    return {"message": message, "nodes": list(nodes or [])}


# --------------------------------------------------
# GUIDES
# --------------------------------------------------

def check_guides(rig_datas=None):

    """
    Checks the rig data 'rig_datas' (every rig data of the scene when None): modules connected, known
    moduleType, attributes of the Guides class, root guide / guides connected and existing, guides shared
    between modules, duplicate module names (side + baseName + index), parent module in the same rig.
    """

    from ..autorig.modules import registry

    issues = []
    rig_datas = [rig for rig in (rig_datas or guideU.list_rig_data()) if rig]

    if not rig_datas:
        return [_issue("Aucun rig data dans la scène.")]

    classes = {}
    parents = guideU.module_parents(guideU.list_modules())

    for rig_data in rig_datas:

        if not cmds.objExists(rig_data):
            issues.append(_issue(f"Rig data introuvable : {rig_data}"))
            continue

        modules = guideU.list_modules(rig_data)

        if not modules:
            issues.append(_issue(f"{rig_data} : aucun module connecté.", [rig_data]))
            continue

        names = {}
        owners = {}

        for module in modules:

            module_type = guideU.get_attribute(module, "moduleType", as_string=True)

            if not module_type:
                issues.append(_issue(f"{module} : pas d'attribut moduleType.", [module]))
                continue

            if module_type not in classes:
                classes[module_type] = registry.get_module_class(module_type)

            guides_class = classes[module_type]

            if not guides_class:
                issues.append(_issue(f"{module} : moduleType inconnu '{module_type}'.", [module]))
            else:
                missing = [attr for attr in getattr(guides_class, "ATTRIBUTES", ()) or ()
                           if not cmds.attributeQuery(attr, node=module, exists=True)]

                if missing:
                    issues.append(_issue(f"{module} : attribut(s) manquant(s) {', '.join(missing)}.", [module]))

            # Guides
            root = guideU.root_guide(module)

            if not root:
                issues.append(_issue(f"{module} : pas de root guide.", [module]))

            guides = guideU.module_guides(module)

            if not guides:
                issues.append(_issue(f"{module} : aucun guide connecté.", [module]))

            for guide in guides:
                owners.setdefault(guide, []).append(module)

            # Unique name in the rig
            key = (
                guideU.get_attribute(module, "side", as_string=True),
                guideU.get_attribute(module, "baseName", as_string=True),
                guideU.get_attribute(module, "index"),
            )
            names.setdefault(key, []).append(module)

        for guide, guide_modules in owners.items():
            if len(guide_modules) > 1:
                issues.append(_issue(f"{guide} : guide partagé par {', '.join(guide_modules)}.", [guide]))

        for (side, base_name, index), same in names.items():
            if len(same) > 1 and base_name:
                issues.append(_issue(
                    f"{rig_data} : nom en double {side} {base_name} {index} ({', '.join(same)}).", same
                ))

        # Parent module in another rig data
        for module, parent in parents.items():
            if module in modules and parent not in modules:
                issues.append(_issue(
                    f"{module} : parent {parent} dans un autre rig data ({', '.join(guideU.connected_rig_data(parent)) or 'aucun'}).",
                    [module, parent]
                ))

    return issues


# --------------------------------------------------
# GEO
# --------------------------------------------------

def modeling_settings():
    """Settings of the Modeling Checker (default file + user file)."""

    return settingsU.load(MODELING_SETTINGS_PATH, MODELING_APP_NAME, env_var=MODELING_ENV_VAR)


def check_geo(categories=DEFAULT_GEO_CATEGORIES, scope=geoU.SCENE, settings=None):

    """
    Runs the modeling checks of 'categories' (GEO_CATEGORIES, None = all) enabled in the Modeling
    Checker settings. One issue per failing check: "<label> : <count>".
    """

    from .. import modeling_checks

    settings = settings or modeling_settings()
    wanted = set(categories) if categories else None
    issues = []

    for check in modeling_checks.create_all(settings):

        if wanted is not None and check.category not in wanted:
            continue

        if not check.enabled:
            continue

        try:
            items = check.check(scope)
        except Exception as error:
            issues.append(_issue(f"[{check.category}] {check.label} : erreur du check ({error})."))
            continue

        if items:
            issues.append(_issue(f"[{check.category}] {check.label} : {len(items)}", items))

    return issues


# --------------------------------------------------
# SCENE
# --------------------------------------------------

DEFAULT_NAMESPACES = {"UI", "shared"}


def check_scene():

    """Unknown nodes and plugins, extra namespaces, unloaded references, extra display / render layers."""

    issues = []

    unknown = cmds.ls(type=("unknown", "unknownDag", "unknownTransform")) or []

    if unknown:
        issues.append(_issue(f"Nodes inconnus : {len(unknown)}", unknown))

    plugins = cmds.unknownPlugin(query=True, list=True) or []

    if plugins:
        issues.append(_issue(f"Plugins inconnus : {', '.join(plugins)}"))

    namespaces = [
        namespace for namespace in cmds.namespaceInfo(":", listOnlyNamespaces=True, recurse=True) or []
        if namespace not in DEFAULT_NAMESPACES
    ]

    if namespaces:
        issues.append(_issue(f"Namespaces : {', '.join(namespaces)}"))

    unloaded = []

    for reference in cmds.ls(type="reference") or []:
        if reference == "sharedReferenceNode" or reference.startswith("_UNKNOWN_REF_NODE_"):
            continue

        try:
            if not cmds.referenceQuery(reference, isLoaded=True):
                unloaded.append(reference)
        except RuntimeError:
            continue

    if unloaded:
        issues.append(_issue(f"Références non chargées : {', '.join(unloaded)}", unloaded))

    layers = [layer for layer in cmds.ls(type="displayLayer") or [] if layer != "defaultLayer"
              and not cmds.referenceQuery(layer, isNodeReferenced=True)]

    if layers:
        issues.append(_issue(f"Display layers : {', '.join(layers)}", layers))

    render_layers = [layer for layer in cmds.ls(type="renderLayer") or []
                     if layer != "defaultRenderLayer" and not layer.endswith(":defaultRenderLayer")]

    if render_layers:
        issues.append(_issue(f"Render layers : {', '.join(render_layers)}", render_layers))

    return issues


# --------------------------------------------------
# REPORT
# --------------------------------------------------

def issues_text(issues, limit=3):
    """'n problème(s) : a | b | c (+k)' or 'OK'."""

    if not issues:
        return "OK"

    messages = [issue["message"] for issue in issues]
    text = " | ".join(messages[:limit])

    if len(messages) > limit:
        text += f" (+{len(messages) - limit})"

    return f"{len(issues)} problème(s) : {text}"


def issue_nodes(issues):
    nodes = []

    for issue in issues or []:
        for node in issue.get("nodes") or []:
            if node not in nodes:
                nodes.append(node)

    return nodes
