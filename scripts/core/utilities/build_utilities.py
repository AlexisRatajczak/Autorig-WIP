# ====================================================================================================================
# BUILD UTILITIES
# ====================================================================================================================
#
#   The full build of a character (used by the Build tab), in main phases, each an ordered list of steps:
#
#       Import      modeling, structure, guides                     (+ custom steps)
#       PreBuild    check guides, check geo, check scene            (+ custom steps)
#       Build       rig (PreBuild -> MainBuild -> PostBuild)        (+ custom steps)
#       PostBuild   shapes, blendshapes, skin, rbf                  (+ custom steps)
#       Clean       delete guides, delete unknown, delete nodes     (+ custom steps)
#
#   Every step is Python CODE run by run_script (same variables for all): the base steps are the code files
#   of the 'steps' folder (scripts/steps, written with the api, read only in the tab), the custom steps are
#   'code' (Python typed in the tab, editable) and 'script' (a .py file). copy_as_code() turns a base step
#   into an editable Python Code step. A step of the build is a dict {"id", "type", "enabled", "label",
#   "options", ...} whose type is a step key.
#
#   The character folder is a data_utilities.DataFolder: initialized by a hidden .data/build.json (which also
#   stores the build config), one versioned sub folder per data type (<folder>/.data/<type>/vNNN/*.json).
#
#   PHASES      PHASES, PHASE_KEYS, phase_info(key)
#   STEPS       load_steps(reload), step_info(key), step_code(key), STEP_KEYS, CUSTOM_STEPS, needs_file(key),
#               can_export(key), is_custom(key), default_options(key), addable_types(phase),
#               new_step(key, **values), step_label(step), step_summary(key, options), copy_as_code(step)
#   LAYOUT      default_layout(), normalize_layout(config), layout_steps(layout, phases, enabled_only)
#   FOLDER      data_folder(path), is_initialized(path), initialize(path, name), load_build_config(path),
#               save_build_config(path, config), scripts_dir(path)
#   VERSIONS    list_versions, latest_version, resolve_version, version_dir, list_version_files, version_info
#   RUN         run_step(key, paths, context, options)  - one step (its class run()), returns (summary, context)
#               run_script(path, code, context, files, options, step_id) - Python of every step
#               StepWarning, StepError, is_step_warning(error) - problems (not blocking) / error, with nodes
#   EXPORT      export_step(key, folder, context, comment) - new version, returns (summary, version, path)
#   CONFIG      save_config(path, config), load_config(path) - standalone config file (copy of build.json config)
#
#   'context' is a dict shared by the steps of one build: {"rig_data", "rig_datas", "folder", "issues"}.
#   The guides step fills "rig_datas", the checks fill "issues" {step id: [issues]}.
#
# ====================================================================================================================

import copy
import importlib
import json
import os
import pprint
import uuid

import maya.cmds as cmds

from . import data_utilities as dataU
from . import check_utilities as checkU
from . import clean_utilities as cleanU

from importlib import reload

reload(dataU)
reload(checkU)
reload(cleanU)


LATEST = dataU.LATEST
CONFIG_VERSION = 2
LAYOUT_FORMAT = 2

# 'steps' package next to 'core' ('scripts.steps' when this module is 'scripts.core...', else 'steps').
_STEPS_PACKAGE = __name__.split("core.utilities")[0] + "steps"


# --------------------------------------------------
# PHASES
# --------------------------------------------------

PHASES = (
    ("import", "Import", "Scènes de modeling / structure et guides"),
    ("prebuild", "PreBuild", "Vérifications avant le build"),
    ("build", "Build", "Build des rig data"),
    ("postbuild", "PostBuild", "Data appliquée sur le rig : shapes, blendshapes, skin, rbf"),
    ("clean", "Clean", "Nettoyage de la scène (étapes décochées par défaut)"),
)

PHASE_KEYS = tuple(key for key, _, _ in PHASES)


def phase_info(key):
    for phase, label, description in PHASES:
        if phase == key:
            return {"key": phase, "label": label, "description": description}

    raise KeyError(f"Phase inconnue : {key}")


# --------------------------------------------------
# STEPS (Python code files of the steps folder + the custom code / script steps)
# --------------------------------------------------

# Data steps in build order (Data panel import, api).
STEP_KEYS = ("modeling", "structure", "guides", "rig", "shapes", "blendshapes", "skin", "rbf")

STEP_VARIABLES = "cmds, mel, log, context, folder, rig_datas, files, options, step_id, StepWarning, StepError"


class StepWarning(Exception):
    """A step that ran but found problems: status warning, the build goes on. 'nodes': Select Problems."""

    STEP_WARNING = True

    def __init__(self, text, nodes=None):
        super().__init__(text)
        self.nodes = list(nodes or [])


class StepError(RuntimeError):
    """A failing step with the nodes in cause ('nodes': Select Problems)."""

    def __init__(self, text, nodes=None):
        super().__init__(text)
        self.nodes = list(nodes or [])


def _custom(key, label, kind, description, option):
    return {
        "key": key, "label": label, "description": description, "phase": None, "order": 1000, "kind": kind,
        "default": False, "enabled": True, "unique": False, "options": [option], "custom": True,
        "path": None, "code": "",
    }


# Editable steps (any phase, several times): their code is in their options.
CUSTOM_STEPS = {
    "code": _custom(
        "code", "Python Code", "code", f"Code Python modifiable (variables : {STEP_VARIABLES})",
        {"name": "code", "widget": "code", "label": "Code Python", "default": "", "choices": None},
    ),
    "script": _custom(
        "script", "Python Script", "script", "Lance un fichier .py (mêmes variables que Python Code)",
        {"name": "path", "widget": "file", "label": "Script .py", "default": "", "choices": None},
    ),
}


def steps_package(reload_package=False):
    """
    The steps package. Reloaded when asked, and whenever the version in memory is an old one (Maya keeps
    the modules imported in the session: an older steps/__init__.py stays loaded otherwise).
    """

    package = importlib.import_module(_STEPS_PACKAGE)

    if reload_package or not hasattr(package, "read_step"):
        package = importlib.reload(package)

    return package


def load_steps(reload_modules=False):
    """
    {key: step info} : the code files of the steps folder (read only, sorted by phase / order), then the
    custom steps (code, script). The files are re-read when they changed (or with reload_modules).
    """

    steps = steps_package(reload_package=reload_modules).load(reload_files=reload_modules)
    steps.update(copy.deepcopy(CUSTOM_STEPS))

    return steps


def step_info(key):
    """{"key", "label", "description", "phase", "order", "kind", "default", "enabled", "unique", "options",
    "custom", "path", "code"} of a step type."""

    steps = load_steps()

    if key not in steps:
        raise KeyError(f"Type d'étape inconnu : {key}")

    return steps[key]


def step_code(key, strip=True):
    """Python code of a base step (without its STEP block with 'strip')."""

    code = step_info(key)["code"]

    return steps_package().strip_step_block(code) if strip and code else code


def needs_file(key):
    steps = load_steps()
    return key in steps and steps[key]["kind"] == "data"


def can_export(key):
    return key in dataU.DATA_TYPES


def is_custom(key):
    return bool(step_info(key)["custom"])


def default_options(key):
    return {option["name"]: copy.deepcopy(option["default"]) for option in step_info(key)["options"]}


def addable_types(phase):
    """Step types that can be added to 'phase': its own types, the custom ones, then the other phases."""

    steps = load_steps()

    own = [key for key, info in steps.items() if info["phase"] == phase]
    custom = [key for key, info in steps.items() if info["custom"]]
    others = [key for key, info in steps.items() if not info["custom"] and info["phase"] != phase]

    return own + custom + others


def new_step(key, **values):
    """New step dict of type 'key' (unique types: id = key, else a random id)."""

    info = step_info(key)
    step = {
        "id": key if info["unique"] else f"{key}_{uuid.uuid4().hex[:6]}",
        "type": key,
        "enabled": info["enabled"],
        "label": "",
        "options": default_options(key),
    }

    options = values.pop("options", None) or {}
    step["options"].update(copy.deepcopy(options))
    step.update(values)

    return step


def step_label(step):
    """Label of a step: custom label, script file name, or the type label."""

    if step.get("label"):
        return step["label"]

    path = (step.get("options") or {}).get("path") if step.get("type") == "script" else None

    return os.path.basename(path) if path else step_info(step["type"])["label"]


def _short(text, count=3):
    items = [item.strip() for item in str(text or "").replace(",", "\n").splitlines() if item.strip()]
    return ", ".join(items[:count]) + (f" (+{len(items) - count})" if len(items) > count else "")


def step_summary(key, options=None):
    """Short text of the options of a step (step row of the Build tab), from its option widgets."""

    values = default_options(key)
    values.update(options or {})
    parts = []

    for option in step_info(key)["options"]:
        value = values.get(option["name"])
        widget = option["widget"]

        if widget == "bool":
            if value:
                parts.append(option["label"].split(":")[0].split("(")[0].strip())
        elif widget == "choices":
            parts.append(", ".join(value or []) or "aucun")
        elif widget == "lines":
            parts.append(_short(value) or "vide")
        elif widget == "file":
            parts.append(os.path.basename(value or "") or "aucun fichier")
        elif widget == "code":
            lines = [line for line in (value or "").splitlines() if line.strip() and not line.strip().startswith("#")]
            parts.append(f"{len(lines)} ligne(s)" if lines else "aucun code")
        elif value not in (None, ""):
            parts.append(f"{option['name']} = {value}")

    return " · ".join(parts)


def copy_as_code(step):

    """
    Values of a new Python Code step made from the base step 'step' (dict): its code without the STEP
    block, after an 'options = {...}' line holding the options of 'step'. Returns {"label", "options"}.
    """

    info = step_info(step["type"])
    options = default_options(step["type"])
    options.update(step.get("options") or {})

    header = [
        f"# Copie de l'étape '{step_label(step)}' ({os.path.basename(info['path'] or '')}) : code modifiable.",
        f"# Variables : {STEP_VARIABLES}",
        "",
    ]

    if options:
        header += [f"options = {pprint.pformat(options, sort_dicts=False)}", ""]

    if info["kind"] == "data":
        header += ["# files est vide hors étape data : le code prend la dernière version du dossier.", ""]

    code = "\n".join(header) + "\n" + step_code(step["type"])

    return {"label": f"{step_label(step)} (code)", "options": {"code": code}}


# --------------------------------------------------
# LAYOUT
# --------------------------------------------------

def default_layout():
    """{"format", "phases": {phase: {"enabled", "steps": [step]}}} with the DEFAULT steps of every phase."""

    steps = load_steps()
    phases = {}

    for phase in PHASE_KEYS:
        keys = [key for key, info in steps.items() if info["phase"] == phase and info["default"]]
        phases[phase] = {"enabled": True, "steps": [new_step(key) for key in keys]}

    return {"format": LAYOUT_FORMAT, "phases": phases}


def normalize_layout(config):

    """
    Layout from a saved config: the current format (unknown types dropped, ids made unique, missing
    options filled), or the old flat one {step: {"enabled", "version", ...}} applied on the default layout.
    """

    if not isinstance(config, dict) or not config:
        return default_layout()

    if "phases" not in config:
        layout = default_layout()

        for phase in layout["phases"].values():
            for step in phase["steps"]:
                values = config.get(step["type"])

                if isinstance(values, dict):
                    step.update({key: value for key, value in values.items() if key not in ("id", "type")})

        return layout

    steps = load_steps()
    layout = {"format": LAYOUT_FORMAT, "phases": {}}
    used = set()

    for phase in PHASE_KEYS:
        source = config["phases"].get(phase) or {}
        result = []

        for values in source.get("steps") or []:
            key = values.get("type") if isinstance(values, dict) else None

            if key not in steps:
                if key:
                    print(f"Build : étape '{key}' ignorée (aucune classe dans le dossier steps).")
                continue

            step = new_step(key)
            options = dict(step["options"])
            options.update(values.get("options") or {})
            step.update(values)
            step["options"] = options

            if step["id"] in used:
                if steps[key]["unique"]:
                    continue
                step["id"] = new_step(key)["id"]

            used.add(step["id"])
            result.append(step)

        layout["phases"][phase] = {"enabled": bool(source.get("enabled", True)), "steps": result}

    return layout


def layout_steps(layout, phases=None, enabled_only=True):
    """[(phase, step)] of 'layout' in build order (only checked steps of checked phases with enabled_only)."""

    result = []

    for phase in PHASE_KEYS:
        if phases and phase not in phases:
            continue

        data = layout["phases"].get(phase) or {}

        if enabled_only and not data.get("enabled", True):
            continue

        for step in data.get("steps") or []:
            if not enabled_only or step.get("enabled", True):
                result.append((phase, step))

    return result


# --------------------------------------------------
# FOLDER
# --------------------------------------------------

def data_folder(path):
    return dataU.DataFolder(path)


def is_initialized(path):
    return dataU.DataFolder(path).is_initialized()


def initialize(path, name=None, config=None):
    return dataU.DataFolder(path).initialize(name=name, config=config)


def load_build_config(path):
    """Build tab config stored in <folder>/.data/build.json ({} when none)."""

    return dataU.DataFolder(path).load_build().get("config") or {}


def save_build_config(path, config):
    return dataU.DataFolder(path).save_build(config=config)


def scripts_dir(path, create=True):
    """<folder>/.data/scripts (custom build scripts), created when 'create'. None without folder."""

    if not path:
        return None

    directory = os.path.join(dataU.DataFolder(path).data_dir, "scripts") if is_initialized(path) else path

    if create and not os.path.isdir(directory):
        os.makedirs(directory)

    return directory


def folder_overview(path):
    """{type: [{"version", "info", "files"}]} of the folder (DataFolder.overview)."""

    return dataU.DataFolder(path).overview() if path else {}


def read_file(path, key=None):
    """DataFile instance of a .json (type detected, or forced with 'key')."""

    return dataU.read(path, key=key)


# --------------------------------------------------
# VERSIONS (folder path wrappers)
# --------------------------------------------------

def list_versions(folder, key):
    return dataU.DataFolder(folder).list_versions(key) if folder else []


def latest_version(folder, key):
    return dataU.DataFolder(folder).latest_version(key) if folder else None


def resolve_version(folder, key, version):
    return dataU.DataFolder(folder).resolve_version(key, version) if folder else None


def version_dir(folder, key, version):
    return dataU.DataFolder(folder).version_dir(key, version) if folder else None


def list_version_files(folder, key, version=LATEST):
    return dataU.DataFolder(folder).list_version_files(key, version) if folder else []


def version_info(folder, key, version=LATEST):
    return dataU.DataFolder(folder).version_info(key, version) if folder else {}


# --------------------------------------------------
# RUN
# --------------------------------------------------

def is_step_warning(error):
    """Step that ran with problems (StepWarning, checked by attribute: works across reloads / module copies)."""

    return bool(getattr(error, "STEP_WARNING", False))


def run_script(path=None, code=None, context=None, files=None, options=None, step_id=None, filename=None):

    """
    Runs the Python of a step (base step file, Python Code or Python Script): the .py 'path' or the 'code',
    with the variables cmds, mel, log, context, folder, rig_datas, files, options, step_id, StepWarning and
    StepError. When the code defines run(context), it is called after. The text returned by run() (or the
    'result' variable) is the step summary.
    """

    from .. import log
    import maya.mel as mel

    context = context if context is not None else {}

    if path:
        if not os.path.isfile(path):
            raise ValueError(f"Script introuvable : {path}")

        with open(path, "r", encoding="utf-8") as file:
            code = file.read()

        filename = filename or path

    if not (code or "").strip():
        raise ValueError("Pas de code (bouton Options).")

    rig_datas = [rig for rig in context.get("rig_datas") or [] if rig] or (
        [context["rig_data"]] if context.get("rig_data") else []
    )

    namespace = {
        "__name__": "__main__",
        "__file__": filename or "<build code>",
        "cmds": cmds,
        "mel": mel,
        "log": log,
        "context": context,
        "folder": context.get("folder"),
        "rig_datas": rig_datas,
        "files": list(files or []),
        "options": dict(options or {}),
        "step_id": step_id,
        "StepWarning": StepWarning,
        "StepError": StepError,
    }

    exec(compile(code, filename or "<build code>", "exec"), namespace)

    result = namespace.get("result")

    if callable(namespace.get("run")):
        result = namespace["run"](context)

    return str(result) if result is not None else "OK"


def run_step(key, paths=None, context=None, options=None, step_id=None):

    """
    Run one step of type 'key' with run_script: the code file of a base step (steps folder), the code of a
    Python Code step, or the file of a Python Script step. 'paths': files of a data step. Returns (summary
    text, context). Raises the step errors (StepWarning for a step that ran with problems: is_step_warning).
    """

    context = context if context is not None else {}
    info = step_info(key)
    values = default_options(key)
    values.update(options or {})
    kwargs = {"context": context, "files": paths, "options": values, "step_id": step_id}

    if info["kind"] == "code":
        text = run_script(code=values.get("code"), filename=f"<{step_id or 'code'}>", **kwargs)
    elif info["kind"] == "script":
        if not values.get("path"):
            raise ValueError("Pas de script (bouton Options).")
        text = run_script(path=values["path"], **kwargs)
    else:
        text = run_script(code=info["code"], filename=info["path"], **kwargs)

    return text, context


# --------------------------------------------------
# EXPORT
# --------------------------------------------------

def export_step(key, folder, context=None, comment="", version=None):

    """
    Export the scene data of 'key' into a new version of 'folder' ('version': add to that existing
    version). Guides: one file per rig data (context "rig_datas", else every rig data of the scene).
    Returns (summary, version, version folder).
    """

    data_folder = dataU.DataFolder(folder)
    datas, version = data_folder.export(key, context=context, comment=comment, version=version)

    if len(datas) > 1:
        text = " | ".join(f"{os.path.basename(data.path)} : {data.summary()}" for data in datas)
    else:
        text = datas[0].summary()

    return text, version, os.path.dirname(datas[0].path)


# --------------------------------------------------
# CONFIG (standalone file)
# --------------------------------------------------

def save_config(path, config):
    data = dict(config)
    data["version"] = CONFIG_VERSION

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


def load_config(path):
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict) or "steps" not in data:
        raise ValueError(f"'{os.path.basename(path)}' n'est pas une config de build.")

    return data
