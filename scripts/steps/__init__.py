# ====================================================================================================================
# STEPS
# ====================================================================================================================
#
#   Every base step of the Build tab is a Python CODE file of this folder, written with the api. The file
#   starts with a STEP dict (name, phase, options...), then the code run by the build:
#
#       STEP = {
#           "key": "my_step",                   # unique key (saved in build.json)
#           "label": "My Step",
#           "phase": "postbuild",               # import | prebuild | build | postbuild | clean
#           "order": 50,                        # position in the phase of the default layout
#           "kind": "custom",                   # data (gets the version files) | rig | check | clean | custom
#           "default": False,                   # in the default layout
#           "enabled": True,                    # checked when added
#           "unique": True,                     # only once in the build
#           "options": [("factor", "float", "Facteur", 1.0)],     # (name, widget, label, default[, choices])
#       }
#
#       from api import cmds_shapes
#
#       def run(context):
#           ...                                 # options["factor"], rig_datas, files, folder, cmds, log...
#           return "texte du status"
#
#   The code runs exactly like a 'Python Code' step of the tab (build_utilities.run_script), so the code of a
#   base step can be copied into a Python Code step and edited there (base steps themselves are read only).
#   Variables: cmds, mel, log, context, folder, rig_datas, files, options, step_id, StepWarning, StepError.
#
#   The files are only READ (ast), never imported: listing the steps costs nothing, the api is loaded when a
#   step runs. New file here = new step in the '+ Add Step' menu of its phase. Files starting with '_' skipped.
#
#   load(reload_files)          - {key: step info}, sorted by phase then order (cached by file date)
#   get(key)                    - step info of a key (KeyError when unknown)
#   strip_step_block(code)      - code without its STEP dict (copy into a Python Code step)
#
# ====================================================================================================================

import ast
import os

PHASE_ORDER = ("import", "prebuild", "build", "postbuild", "clean")
FOLDER = os.path.dirname(os.path.abspath(__file__))

_CACHE = {"signature": None, "steps": {}}

DEFAULTS = {
    "label": None,
    "description": "",
    "phase": "postbuild",
    "order": 100,
    "kind": "custom",
    "default": False,
    "enabled": True,
    "unique": True,
    "options": [],
}


def _files():
    files = []

    for root, dirs, names in os.walk(FOLDER):
        dirs[:] = [name for name in dirs if not name.startswith(("_", "."))]

        for name in names:
            if name.endswith(".py") and not name.startswith("_"):
                files.append(os.path.join(root, name))

    return sorted(files)


def _option(value):
    """(name, widget, label, default[, choices]) or dict -> option dict."""

    if isinstance(value, dict):
        option = {"name": None, "widget": "text", "label": None, "default": None, "choices": None}
        option.update(value)
    else:
        name, widget, label, default, *rest = value
        option = {"name": name, "widget": widget, "label": label, "default": default, "choices": rest[0] if rest else None}

    option["label"] = option["label"] or option["name"]
    return option


def _step_node(tree):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "STEP" for t in node.targets):
            return node

    return None


def read_step(path):
    """Step info of a code file: STEP dict + path + code ({} without STEP / invalid)."""

    with open(path, "r", encoding="utf-8") as file:
        code = file.read()

    try:
        tree = ast.parse(code, path)
        node = _step_node(tree)
        values = ast.literal_eval(node.value) if node else None
    except (SyntaxError, ValueError) as error:
        print(f"steps : {os.path.basename(path)} ignoré ({error})")
        return {}

    if not isinstance(values, dict) or not values.get("key"):
        return {}

    info = dict(DEFAULTS)
    info.update(values)
    info["label"] = info["label"] or info["key"]
    info["options"] = [_option(option) for option in info["options"] or []]
    info["custom"] = False
    info["path"] = path
    info["code"] = code

    return info


def load(reload_files=False):
    """{key: step info} of the folder, sorted by phase then order. Re-read when a file changed."""

    files = _files()
    signature = tuple((path, os.path.getmtime(path)) for path in files)

    if not reload_files and signature == _CACHE["signature"]:
        return dict(_CACHE["steps"])

    found = {}

    for path in files:
        info = read_step(path)

        if not info:
            continue

        if info["key"] in found:
            print(f"steps : key '{info['key']}' en double ({found[info['key']]['path']} / {path})")
            continue

        found[info["key"]] = info

    def sort_key(item):
        phase = item[1]["phase"]
        return PHASE_ORDER.index(phase) if phase in PHASE_ORDER else len(PHASE_ORDER), item[1]["order"], item[0]

    _CACHE["signature"] = signature
    _CACHE["steps"] = dict(sorted(found.items(), key=sort_key))

    return dict(_CACHE["steps"])


def get(key):
    steps = load()

    if key not in steps:
        raise KeyError(f"Type d'étape inconnu : {key}")

    return steps[key]


def strip_step_block(code):
    """'code' without its STEP = {...} block (and the blank lines after it)."""

    try:
        node = _step_node(ast.parse(code))
    except SyntaxError:
        return code

    if not node:
        return code

    lines = code.splitlines()
    del lines[node.lineno - 1:node.end_lineno]

    while lines and not lines[0].strip():
        lines.pop(0)

    return "\n".join(lines) + "\n"
