# ====================================================================================================================
# API - DATA / BUILD
# ====================================================================================================================
#
#   Façade sur data_utilities (fichiers de données par type, dossier de build versionné) et build_utilities
#   (étapes du build complet), comme la tab Build.
#
#       from api import data
#
#       folder = data.init_build_folder("D:/chars/hero", name="hero")      # .data/build.json + dossiers
#       data.export_data("D:/chars/hero", "guides", rig_datas=["facial_RIG_DATA", "body_RIG_DATA"])
#       data.export_data("D:/chars/hero", "skin", comment="retouche épaules")
#       data.build("D:/chars/hero")                                         # toutes les étapes, latest
#
#       skin = data.read_data("D:/chars/hero/.data/skin/v002/hero.skin.json")   # SkinData (type détecté)
#       skin.import_scene(normalize=True)
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   TYPES       DATA_TYPES, BUILD_STEPS, get_data_type(key), read_data(path, key)
#               DataFile, GuidesData, CtrlShapesData, BlendshapesData, SkinData, RbfData, SceneFile,
#               ModelingData, StructureData, DataFolder
#   FOLDER      get_build_folder(path), is_build_folder(path), init_build_folder(path, name)
#               list_versions(path, key), latest_version(path, key), list_version_files(path, key, version),
#               version_info(path, key, version), folder_overview(path)
#   EXPORT      export_data(path, key, comment, version, **context)    - nouvelle version (ou ajout à 'version')
#   IMPORT      import_data(path, key, version, files, **context)      - fichiers d'une version (latest)
#               import_files(key, paths, context)                      - fichiers donnés (étapes data du build)
#   BUILD       PHASES, load_steps() (code du dossier scripts/steps), get_step(key), get_step_code(key),
#               StepWarning, default_layout(),
#               new_step(type), get_build_layout(path),
#               run_step(key, paths, context, options), run_script(path, code, context),
#               build(path, steps, versions, rig_data, stop_on_error, layout, phases)
#   CHECKS      check_guides(rig_datas), check_geo(categories), check_scene(), issues_text(issues),
#               issue_nodes(issues), check_result(issues, strict)      - OK / StepWarning / StepError
#   CLEAN       delete_nodes(patterns), delete_guides(rig_datas, with_data), delete_unknown(), delete_unused(),
#               delete_empty_groups()
#
# ====================================================================================================================

import os

from core.utilities import data_utilities
from core.utilities import build_utilities
from core.utilities import check_utilities
from core.utilities import clean_utilities

from importlib import reload

reload(data_utilities)
reload(check_utilities)
reload(clean_utilities)
reload(build_utilities)


__all__ = [
    # types
    "DATA_TYPES", "BUILD_STEPS", "get_data_type", "read_data",
    "DataFile", "GuidesData", "CtrlShapesData", "BlendshapesData", "SkinData", "RbfData", "SceneFile",
    "ModelingData", "StructureData", "DataFolder",
    # folder
    "get_build_folder", "is_build_folder", "init_build_folder", "list_versions", "latest_version",
    "list_version_files", "version_info", "folder_overview",
    # export / import
    "export_data", "import_data", "import_files",
    # build
    "run_step", "run_script", "is_step_warning", "StepWarning", "PHASES", "load_steps", "get_step",
    "get_step_code", "default_layout", "new_step",
    "get_build_layout", "build",
    # checks / clean
    "check_guides", "check_geo", "check_scene", "issues_text", "issue_nodes", "check_result",
    "delete_nodes", "delete_guides", "delete_unknown", "delete_unused", "delete_empty_groups",
]


# --------------------------------------------------
# TYPES
# --------------------------------------------------

DATA_TYPES = data_utilities.DATA_TYPES
BUILD_STEPS = build_utilities.STEP_KEYS

DataFile = data_utilities.DataFile
GuidesData = data_utilities.GuidesData
CtrlShapesData = data_utilities.CtrlShapesData
BlendshapesData = data_utilities.BlendshapesData
SkinData = data_utilities.SkinData
RbfData = data_utilities.RbfData
SceneFile = data_utilities.SceneFile
ModelingData = data_utilities.ModelingData
StructureData = data_utilities.StructureData
DataFolder = data_utilities.DataFolder

get_data_type = data_utilities.get_type
read_data = data_utilities.read

# --------------------------------------------------
# FOLDER
# --------------------------------------------------

get_build_folder = data_utilities.DataFolder
is_build_folder = build_utilities.is_initialized


def init_build_folder(path, name=None):
    """Initialise le dossier (.data caché + build.json + un dossier par type). Retourne le DataFolder."""

    folder = data_utilities.DataFolder(path)
    folder.initialize(name=name)

    return folder


list_versions = build_utilities.list_versions
latest_version = build_utilities.latest_version
list_version_files = build_utilities.list_version_files
version_info = build_utilities.version_info
folder_overview = build_utilities.folder_overview


# --------------------------------------------------
# EXPORT / IMPORT
# --------------------------------------------------

def export_data(path, key, comment="", version=None, **context):

    """
    Exporte la scène pour le type 'key' dans une nouvelle version du dossier de build 'path' (ou dans la
    version existante 'version'). context : rig_data, rig_datas (guides), meshes (skin), blendshapes,
    controls (shapes), rbfs, nodes (modeling / structure)... Retourne (résumé, version, dossier de la version).
    """

    return build_utilities.export_step(key, path, context=context, comment=comment, version=version)


def import_data(path, key, version=data_utilities.LATEST, files=None, **context):

    """
    Importe les fichiers d'une version (latest par défaut) du type 'key'. files : noms des fichiers à
    prendre (None = tous). Retourne (résumé, context).
    """

    paths = build_utilities.list_version_files(path, key, version)

    if files is not None:
        paths = [file for file in paths if os.path.basename(file) in files]

    return import_files(key, paths, context), context


def import_files(key, paths, context=None, **options):

    """
    Importe les fichiers 'paths' du type 'key' (read_data -> import_scene), dans l'ordre. 'context' (dict) est
    complété par l'import (guides : context["rig_datas"]). 'options' : passées à import_scene (ex : blendshapes
    connections=False). Retourne le résumé ; erreur au 1er fichier en échec.
    """

    context = context if context is not None else {}
    paths = [path for path in paths or [] if path]

    if not paths:
        raise ValueError(f"{key} : aucun fichier à importer (pas de version / fichiers décochés).")

    texts = []

    for path in paths:
        name = os.path.basename(path)

        try:
            data = data_utilities.read(path, key=key)
            text = data.report_text(data.import_scene(context, **options))
        except Exception as error:
            raise RuntimeError(f"{name} : {error}") from error

        texts.append(f"{name} : {text}" if len(paths) > 1 else text)

    return " | ".join(texts)


# --------------------------------------------------
# BUILD
# --------------------------------------------------

run_step = build_utilities.run_step
run_script = build_utilities.run_script
is_step_warning = build_utilities.is_step_warning
StepWarning = build_utilities.StepWarning

PHASES = build_utilities.PHASE_KEYS
load_steps = build_utilities.load_steps         # {key: étape} : fichiers de code du dossier scripts/steps
get_step = build_utilities.step_info            # infos + code d'une étape
get_step_code = build_utilities.step_code       # code Python d'une étape (sans le bloc STEP)
default_layout = build_utilities.default_layout
new_step = build_utilities.new_step


def get_build_layout(path):
    """Phases / étapes de la tab Build enregistrées dans <path>/.data/build.json (layout par défaut sinon)."""

    config = build_utilities.load_build_config(path) if path and build_utilities.is_initialized(path) else {}
    return build_utilities.normalize_layout(config.get("steps"))


def _step_files(path, step, versions):
    version = versions.get(step["id"], versions.get(step["type"], step.get("version") or data_utilities.LATEST))
    unchecked = set(step.get("unchecked") or [])

    files = [file for file in build_utilities.list_version_files(path, step["type"], version)
             if os.path.basename(file) not in unchecked]

    return files + [file for file in step.get("extra") or [] if file not in files]


def build(path, steps=None, versions=None, rig_data=None, stop_on_error=True, layout=None, phases=None):

    """
    Build complet depuis le dossier 'path', comme le bouton BUILD : phases Import -> PreBuild -> Build ->
    PostBuild -> Clean et leurs étapes (custom comprises), dans l'ordre et avec les options de la tab
    ('layout' : celui de build.json par défaut).

        steps       ids / types d'étapes à lancer (cochées ou pas) ; None = les étapes cochées
        phases      phases à lancer (None = toutes les phases cochées)
        versions    {id ou type: 'v003'} ; sinon la version choisie dans la tab (latest)
        rig_data    rig buildé quand l'étape guides n'est pas lancée

    Retourne {id d'étape: résumé, 'WARNING : ...' ou 'ERROR : ...'}.
    """

    layout = build_utilities.normalize_layout(layout) if layout else get_build_layout(path)
    versions = versions or {}
    context = {"rig_data": rig_data, "folder": path}
    results = {}

    for phase, step in build_utilities.layout_steps(layout, phases=phases, enabled_only=not steps):

        if steps and step["id"] not in steps and step["type"] not in steps:
            continue

        key = step["type"]

        try:
            paths = _step_files(path, step, versions) if build_utilities.needs_file(key) else None
            text, context = build_utilities.run_step(key, paths, context, step.get("options"), step_id=step["id"])
            results[step["id"]] = text

        except Exception as error:
            if build_utilities.is_step_warning(error):
                results[step["id"]] = f"WARNING : {error}"
                continue

            results[step["id"]] = f"ERROR : {error}"

            if stop_on_error:
                break

    return results


# --------------------------------------------------
# CHECKS / CLEAN (étapes PreBuild / Clean)
# --------------------------------------------------

check_guides = check_utilities.check_guides
check_geo = check_utilities.check_geo
check_scene = check_utilities.check_scene
issues_text = check_utilities.issues_text
issue_nodes = check_utilities.issue_nodes


def check_result(issues, strict=False):

    """
    Résultat d'un check pour une étape du build : 'OK' sans problème ; sinon StepWarning (status warning,
    le build continue) ou, avec 'strict', StepError (erreur). Les deux portent les nodes (Select Problems).
    """

    if not issues:
        return "OK"

    error = build_utilities.StepError if strict else build_utilities.StepWarning
    raise error(check_utilities.issues_text(issues), check_utilities.issue_nodes(issues))

delete_nodes = clean_utilities.delete_nodes
delete_guides = clean_utilities.delete_guides
delete_unknown = clean_utilities.delete_unknown
delete_unused = clean_utilities.delete_unused
delete_empty_groups = clean_utilities.delete_empty_groups
