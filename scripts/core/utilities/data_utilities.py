# ====================================================================================================================
# DATA UTILITIES
# ====================================================================================================================
#
#   One class per .json type of the pipeline, same interface (polymorphism): read / write the file, export the
#   scene into it, import it into the scene, describe it.
#
#       DataFile (base)
#           GuidesData          'guides'        rig data + guide modules       (serialize.export_rig / rebuild_rig)
#           CtrlShapesData      'shapes'        ctrl shapes, colors, widths    (serialize.export / import_ctrl_shapes)
#           BlendshapesData     'blendshapes'   blendShape targets / weights   (blendshape_io)
#           SkinData            'skin'          skin weights per joint / vertex (skin_io)
#           RbfData             'rbf'           fpRbfSolver nodes              (rbf_utilities)
#           SceneFile (Maya .ma / .mb, cmds.file export selected / import)
#               ModelingData    'modeling'      modeling scenes
#               StructureData   'structure'     other Maya scenes (structure, props...)
#
#       data = SkinData.from_scene()            # export the scene
#       data.write(path)                        # files are named '<name>.<type>.json' (SkinData.file_name("hero"))
#       data = read(path)                       # any .json: the right class is detected
#       report = data.import_scene()            # polymorphic: each class imports its own way
#       data.summary(), data.report_text(report)
#
#   DATA FOLDER (character folder, versioned):
#
#       <folder>/.data/build.json                       hidden: marks an initialized folder + build config
#       <folder>/.data/<type>/vNNN/<name>.<type>.json   one version folder per export (several .json allowed)
#       <folder>/.data/<type>/vNNN/version_info.json    date, scene, summary, comment
#
#       folder = DataFolder(path)
#       folder.is_initialized(), folder.initialize(name), folder.load_build(), folder.save_build(config)
#       folder.list_versions(key), folder.list_version_files(key, version), folder.version_info(key, version)
#       folder.export(key, context, comment)    -> new version folder written with the matching DataFile class
#       folder.ensure_type_dirs()               -> <folder>/.data/<type> for every type (done by initialize),
#                                                  old <folder>/<type> versions moved into .data
#       folder.import_dir(key)                  -> latest version folder of a type (file dialogs start there)
#       folder.prepare_version / finalize_version / discard_version -> versioned export from a file dialog
#       folder.export(key, version='v001')      -> add files to an existing version (version_info merged)
#       folder.version_of_path(key, path)       -> version of a file saved in a version folder
#
#   REGISTRY    DATA_TYPES, get_type(key), detect_type(data, path), read(path, key)
#
# ====================================================================================================================

import datetime
import json
import os
import re
import shutil

from importlib import reload


FORMAT_KEY = "data_type"
FILE_VERSION = 1


# ==========================================================
# DATA FILE (base class)
# ==========================================================

class DataFile(object):

    """
    A pipeline .json: its content ('data' dict) and where it comes from ('path').
    Subclasses define KEY / LABEL / DEFAULT_FILE / DETECT_KEYS and the scene side:
    _export_scene(context) -> dict, _import_scene(context, **options) -> report, summary().
    """

    KEY = None
    LABEL = "Data"
    DEFAULT_FILE = "data.json"
    DESCRIPTION = ""
    DETECT_KEYS = ()            # top level keys identifying the type (files written before 'data_type')
    FILE_EXTENSIONS = (".json",)

    @classmethod
    def is_data_file(cls, name):
        """True if the file 'name' is a data file of this kind (version_info.json excluded)."""

        return name != VERSION_INFO_FILE and name.lower().endswith(tuple(cls.FILE_EXTENSIONS))

    # ------------------------------------------------------
    # NAMING  '<name>.<type>.json'
    # ------------------------------------------------------

    @classmethod
    def extension(cls):
        return f".{cls.KEY}.json"

    @classmethod
    def file_name(cls, name=None):
        """'<name>.<type>.json' (ex: 'hero.guides.json'), DEFAULT_FILE without name."""

        return f"{name}{cls.extension()}" if name else cls.DEFAULT_FILE

    @classmethod
    def file_filter(cls):
        """QFileDialog filter: this type first, then any .json."""

        return f"{cls.LABEL} (*{cls.extension()});;JSON (*.json)"

    @classmethod
    def name_from_file(cls, path):
        """'hero' from '.../hero.guides.json' (None if the file is not named '<name>.<type>.json')."""

        base = os.path.basename(path or "")
        return base[:-len(cls.extension())] if base.endswith(cls.extension()) else None

    def __init__(self, data=None, path=None):
        self.data = data if data is not None else {}
        self.path = path

    def __repr__(self):
        return f"<{type(self).__name__} {self.path or '(scene)'}: {self.summary()}>"

    # ------------------------------------------------------
    # FILE
    # ------------------------------------------------------

    @classmethod
    def read(cls, path):
        """Instance of 'cls' from a .json (raises if missing / invalid / of another type)."""

        if not path or not os.path.isfile(path):
            raise FileNotFoundError(f"Fichier introuvable : '{path}'")

        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not cls.matches(data):
            raise ValueError(f"'{os.path.basename(path)}' n'est pas un fichier {cls.LABEL}.")

        return cls(data, path)

    def write(self, path=None):
        """Write the data (+ 'data_type' tag) to 'path' (or self.path). Returns the path."""

        path = path or self.path

        if not path:
            raise ValueError("Pas de chemin de fichier.")

        folder = os.path.dirname(path)

        if folder and not os.path.isdir(folder):
            os.makedirs(folder)

        data = dict(self.data)
        data[FORMAT_KEY] = self.KEY

        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=1)

        self.path = path
        return path

    @classmethod
    def matches(cls, data):
        """True if the dict 'data' is of this type ('data_type' tag, else its top level keys)."""

        if not isinstance(data, dict):
            return False

        if FORMAT_KEY in data:
            return data[FORMAT_KEY] == cls.KEY

        return bool(cls.DETECT_KEYS) and all(key in data for key in cls.DETECT_KEYS)

    # ------------------------------------------------------
    # SCENE (polymorphic)
    # ------------------------------------------------------

    @classmethod
    def from_scene(cls, context=None):
        """New instance holding the current scene data of this type."""

        return cls(cls._export_scene(context or {}))

    @classmethod
    def from_scene_all(cls, context=None):
        """Every instance one export writes (one by default; GuidesData: one per rig data)."""

        return [cls.from_scene(context)]

    def default_name(self, fallback=None):
        """'<name>' of the '<name>.<type>.json' this data is written to (GuidesData: its rig name)."""

        return fallback

    def info(self):
        """Entry of this data file in version_info.json."""

        return {"summary": self.summary()}

    def import_scene(self, context=None, **options):
        """Apply the data on the scene. Returns the import report (dict)."""

        return self._import_scene(context if context is not None else {}, **options)

    @classmethod
    def _export_scene(cls, context):
        raise NotImplementedError

    def _import_scene(self, context, **options):
        raise NotImplementedError

    # ------------------------------------------------------
    # TEXT
    # ------------------------------------------------------

    def summary(self):
        """Short description of the content."""

        return self.LABEL

    def report_text(self, report):
        """Short description of an import report."""

        return str(report)


# ==========================================================
# GUIDES
# ==========================================================

class GuidesData(DataFile):

    KEY = "guides"
    LABEL = "Guides"
    DEFAULT_FILE = "data.guides.json"
    DESCRIPTION = "Rig data + modules (guides)"
    DETECT_KEYS = ("rig_data", "modules")

    @staticmethod
    def _serialize():
        from .. import serialize
        reload(serialize)
        return serialize

    @classmethod
    def _export_scene(cls, context):
        import maya.cmds as cmds

        rig_data = context.get("rig_data")

        if not rig_data or not cmds.objExists(rig_data):
            raise ValueError("Choisis le rig data à exporter.")

        return cls._serialize().export_rig(rig_data)

    @classmethod
    def from_scene_all(cls, context=None):
        """
        One GuidesData per rig data: context "rig_datas" (list), else every '*_RIG_DATA' of the scene.
        Ex: facial + body exported in the same version -> facial.guides.json + body.guides.json.
        """

        import maya.cmds as cmds

        context = context or {}
        rig_datas = context.get("rig_datas")

        if rig_datas is None:
            rig_datas = sorted(cmds.ls("*_RIG_DATA", type="network") or [])

        if not rig_datas:
            raise ValueError("Aucun rig data à exporter.")

        return [cls.from_scene(dict(context, rig_data=rig_data)) for rig_data in rig_datas]

    def default_name(self, fallback=None):
        return self.rig_name() or fallback

    def info(self):
        return {"summary": self.summary(), "rig_name": self.rig_name()}

    MODE_FULL = "full"
    MODE_RIG_DATA = "rig_data"
    MODE_MODULES = "modules"

    def _import_scene(self, context, mode=MODE_FULL, modules=None, **options):
        """mode 'full' (rig data + modules), 'rig_data' (settings only) or 'modules' ('modules' + children)."""

        serialize = self._serialize()

        if mode == self.MODE_RIG_DATA:
            report = serialize.rebuild_rig_data_only(self.data)
        elif mode == self.MODE_MODULES:
            report = serialize.rebuild_modules(self.data, modules or [])
        else:
            report = serialize.rebuild_rig(self.data)

        # Every rig data imported during a build (facial, body...): the rig step builds them all.
        rig_data = report.get("rig_data") or context.get("rig_data")
        context["rig_data"] = rig_data

        if rig_data and rig_data not in context.setdefault("rig_datas", []):
            context["rig_datas"].append(rig_data)

        return report

    def rig_name(self):
        return (self.data.get("rig_data") or {}).get("rig_name")

    def modules(self):
        """Exported modules: [{'node', 'module_type', ...}]."""

        return list(self.data.get("modules") or [])

    def summary(self):
        rig_name = (self.data.get("rig_data") or {}).get("rig_name", "?")
        return f"{rig_name} : {len(self.data.get('modules') or [])} module(s)"

    def report_text(self, report):
        skipped = report.get("skipped") or []
        text = f"{len(report.get('created') or [])} module(s) sur {report.get('rig_data')}"
        return text + (f", {len(skipped)} ignoré(s)" if skipped else "")


# ==========================================================
# CTRL SHAPES
# ==========================================================

class CtrlShapesData(DataFile):

    KEY = "shapes"
    LABEL = "Ctrl Shapes"
    DEFAULT_FILE = "data.shapes.json"
    DESCRIPTION = "Shapes / couleurs / épaisseurs des ctrls"
    DETECT_KEYS = ("controls",)

    @staticmethod
    def _serialize():
        from .. import serialize
        reload(serialize)
        return serialize

    @classmethod
    def _export_scene(cls, context):
        import maya.cmds as cmds

        serialize = cls._serialize()

        # context "controls": nodes to export (selection...), else every '*_ctrl' of the scene.
        nodes = context.get("controls")

        if nodes is None:
            nodes = cmds.ls("*_ctrl", type="transform", long=True) or []

        return serialize.export_ctrl_shapes(controls=serialize.list_ctrls(nodes))

    def _import_scene(self, context, controls=None, shapes=True, color=True, line_width=True, **options):
        return self._serialize().import_ctrl_shapes(
            self.data, controls=controls, shapes=shapes, color=color, line_width=line_width
        )

    def controls(self):
        return sorted(self.data.get("controls") or {})

    def summary(self):
        return f"{len(self.data.get('controls') or {})} ctrl(s)"

    def report_text(self, report):
        return f"{len(report['applied'])} ctrl(s), {len(report['missing'])} absent(s), {len(report['failed'])} échec(s)"


# ==========================================================
# BLENDSHAPES
# ==========================================================

class BlendshapesData(DataFile):

    KEY = "blendshapes"
    LABEL = "Blendshapes"
    DEFAULT_FILE = "data.blendshapes.json"
    DESCRIPTION = "BlendShapes (targets, inbetweens, poids, connexions des ctrls / conditions)"
    DETECT_KEYS = ("blendshapes",)

    @staticmethod
    def _io():
        from ..blendshape import blendshape_io
        reload(blendshape_io)
        return blendshape_io

    @classmethod
    def _export_scene(cls, context):
        io = cls._io()
        nodes = context.get("blendshapes") or io.list_scene_blendshapes()
        return io.export_blendshapes(nodes)

    def _import_scene(self, context, selection=None, base_mesh=None, replace=True, weights=True, connections=True, **options):
        return self._io().import_blendshapes(
            self.data, selection=selection, base_mesh=base_mesh, replace=replace, weights=weights,
            connections=connections
        )

    def connection_count(self):
        """Number of targets saved with a weight connection."""

        return sum(
            1 for bs in (self.data.get("blendshapes") or {}).values()
            for target in bs.get("targets") or [] if target.get("connection")
        )

    def nodes(self):
        return list(self.data.get("blendshapes") or {})

    def entries(self):
        """[(node, base_mesh, [targets])] (file order)."""

        return self._io().summary(self.data)

    def warnings(self):
        return list(self.data.get("warnings") or [])

    def summary(self):
        blendshapes = self.data.get("blendshapes") or {}
        targets = sum(len(bs.get("targets") or []) for bs in blendshapes.values())
        return f"{len(blendshapes)} blendShape(s), {targets} target(s), {self.connection_count()} connexion(s)"

    def report_text(self, report):
        return (f"{len(report['targets'])} target(s) sur {len(report['nodes'])} blendShape(s), "
                f"{len(report.get('connections') or [])} connexion(s), {len(report['warnings'])} warning(s)")


# ==========================================================
# SKIN
# ==========================================================

class SkinData(DataFile):

    KEY = "skin"
    LABEL = "Skin"
    DEFAULT_FILE = "data.skin.json"
    DESCRIPTION = "Poids de skin par joint et par vertex"
    DETECT_KEYS = ("meshes",)

    @staticmethod
    def _io():
        from ..skin import skin_io
        reload(skin_io)
        return skin_io

    @classmethod
    def _export_scene(cls, context):
        io = cls._io()
        meshes = context.get("meshes") or io.list_skinned_meshes()
        return io.export_skins(meshes)

    def _import_scene(self, context, meshes=None, target_mesh=None, normalize=True, **options):
        return self._io().import_skins(self.data, meshes=meshes, target_mesh=target_mesh, normalize=normalize)

    def meshes(self):
        return list(self.data.get("meshes") or {})

    def entries(self):
        """[(mesh, skin_cluster, vertex_count, [joints])] (file order)."""

        return self._io().summary(self.data)

    def summary(self):
        return f"{len(self.data.get('meshes') or {})} mesh(es)"

    def report_text(self, report):
        return f"{len(report['applied'])} mesh(es), {len(report['skipped'])} ignoré(s), {len(report['warnings'])} warning(s)"


# ==========================================================
# RBF
# ==========================================================

class RbfData(DataFile):

    KEY = "rbf"
    LABEL = "RBF"
    DEFAULT_FILE = "data.rbf.json"
    DESCRIPTION = "Nodes RBF (drivers, driven, poses)"
    DETECT_KEYS = ("rbfs",)

    @staticmethod
    def _rbf():
        from . import rbf_utilities
        reload(rbf_utilities)
        return rbf_utilities

    @classmethod
    def _export_scene(cls, context):
        return cls._rbf().export_rbfs(context.get("rbfs"))

    def _import_scene(self, context, names=None, **options):
        return self._rbf().import_rbfs(self.data, names=names)

    def names(self):
        return [rbf.get("name") for rbf in self.data.get("rbfs") or []]

    def summary(self):
        return f"{len(self.data.get('rbfs') or [])} RBF(s)"

    def report_text(self, report):
        return f"{len(report['applied'])} RBF(s), {len(report['failed'])} échec(s)"


# ==========================================================
# SCENE FILES (Maya scenes: modeling, structure)
# ==========================================================

class SceneFile(DataFile):

    """
    A Maya scene (.ma / .mb) used as build data: same interface as the .json types.
        from_scene(context)     -> nodes to export (context "nodes", else the selection)
        write(path)             -> export those nodes (cmds.file exportSelected), .ma or .mb from the extension
        import_scene(context, namespace=None) -> cmds.file import, returns {"nodes": [new nodes]}
    'data' only holds {"nodes": [...]} (export) - the file is the data.
    """

    FILE_EXTENSIONS = (".ma", ".mb")
    DEFAULT_FORMAT = ".ma"

    @classmethod
    def extension(cls):
        return f".{cls.KEY}{cls.DEFAULT_FORMAT}"

    @classmethod
    def file_filter(cls):
        return f"{cls.LABEL} (*.{cls.KEY}.ma *.{cls.KEY}.mb);;Maya Scene (*.ma *.mb)"

    @classmethod
    def name_from_file(cls, path):
        base = os.path.basename(path or "")

        for ext in cls.FILE_EXTENSIONS:
            suffix = f".{cls.KEY}{ext}"

            if base.lower().endswith(suffix):
                return base[:-len(suffix)]

        return None

    @classmethod
    def matches(cls, data):
        return False            # a scene is recognised by its file name, not by a dict

    @classmethod
    def read(cls, path):
        if not path or not os.path.isfile(path):
            raise FileNotFoundError(f"Fichier introuvable : '{path}'")

        if not cls.is_data_file(os.path.basename(path)):
            raise ValueError(f"'{os.path.basename(path)}' n'est pas une scène Maya (.ma / .mb).")

        return cls({}, path)

    @staticmethod
    def _file_type(path):
        return "mayaBinary" if path.lower().endswith(".mb") else "mayaAscii"

    def write(self, path=None):
        """Export the nodes of 'data' (or the selection) to 'path'."""

        import maya.cmds as cmds

        path = path or self.path

        if not path:
            raise ValueError("Pas de chemin de fichier.")

        nodes = [node for node in self.data.get("nodes") or [] if cmds.objExists(node)]

        if not nodes:
            raise ValueError("Rien à exporter : sélectionne les objets de la scène.")

        folder = os.path.dirname(path)

        if folder and not os.path.isdir(folder):
            os.makedirs(folder)

        selection = cmds.ls(selection=True, long=True) or []

        try:
            cmds.select(nodes, replace=True)
            cmds.file(path, force=True, exportSelected=True, type=self._file_type(path),
                      preserveReferences=True, constructionHistory=True, channels=True,
                      constraints=True, expressions=True, shader=True)
        finally:
            if selection:
                cmds.select([node for node in selection if cmds.objExists(node)], replace=True)
            else:
                cmds.select(clear=True)

        self.path = path
        return path

    @classmethod
    def _export_scene(cls, context):
        import maya.cmds as cmds

        nodes = context.get("nodes")

        if nodes is None:
            nodes = cmds.ls(selection=True, long=True) or []

        if not nodes:
            raise ValueError(f"{cls.LABEL} : sélectionne les objets à exporter.")

        return {"nodes": list(nodes)}

    def _import_scene(self, context, namespace=None, **options):
        import maya.cmds as cmds

        if not self.path or not os.path.isfile(self.path):
            raise FileNotFoundError(f"Fichier introuvable : '{self.path}'")

        kwargs = {"namespace": namespace} if namespace else {}

        nodes = cmds.file(
            self.path, i=True, type=self._file_type(self.path), ignoreVersion=True,
            mergeNamespacesOnClash=False, preserveReferences=True, returnNewNodes=True, **kwargs
        ) or []

        return {"nodes": nodes, "file": self.path}

    def summary(self):
        if self.path and os.path.isfile(self.path):
            return f"{os.path.basename(self.path)} ({os.path.getsize(self.path) / 1024.0 / 1024.0:.1f} Mo)"

        return f"{len(self.data.get('nodes') or [])} node(s)"

    def report_text(self, report):
        nodes = report.get("nodes") or []
        transforms = [node for node in nodes if node.count("|") <= 1 and "." not in node]
        return f"{len(nodes)} node(s) importé(s)" + (f" ({len(transforms)} top)" if transforms else "")


class ModelingData(SceneFile):

    KEY = "modeling"
    LABEL = "Modeling"
    DEFAULT_FILE = "data.ma"
    DESCRIPTION = "Scènes de modeling (meshes du personnage)"


class StructureData(SceneFile):

    KEY = "structure"
    LABEL = "Structure"
    DEFAULT_FILE = "data.ma"
    DESCRIPTION = "Autres scènes Maya (structure, props, setup...)"


# ==========================================================
# REGISTRY
# ==========================================================

DATA_TYPES = {
    cls.KEY: cls for cls in (
        ModelingData, StructureData, GuidesData, CtrlShapesData, BlendshapesData, SkinData, RbfData,
    )
}


def get_type(key):
    """DataFile class of 'key' ('guides', 'shapes', 'blendshapes', 'skin', 'rbf')."""

    try:
        return DATA_TYPES[key]
    except KeyError:
        raise KeyError(f"Unknown data type '{key}' : {', '.join(DATA_TYPES)}")


def detect_type(data, path=None):
    """DataFile class matching the dict 'data' (else the '<name>.<type>.json' file name), or None."""

    for cls in DATA_TYPES.values():
        if cls.matches(data):
            return cls

    for cls in DATA_TYPES.values():
        if path and cls.name_from_file(path) is not None:
            return cls

    return None


def read(path, key=None):
    """Instance of the right DataFile class for the .json 'path' ('key' forces the type)."""

    if key:
        return get_type(key).read(path)

    if path.lower().endswith(tuple(SceneFile.FILE_EXTENSIONS)):
        for cls in DATA_TYPES.values():
            if issubclass(cls, SceneFile) and cls.name_from_file(path) is not None:
                return cls.read(path)

        raise ValueError(f"'{os.path.basename(path)}' : scène sans type (nom attendu <name>.modeling.ma / .structure.ma).")

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    cls = detect_type(data, path)

    if cls is None:
        raise ValueError(f"Type de '{os.path.basename(path)}' inconnu.")

    return cls(data, path)


# ==========================================================
# DATA FOLDER
# ==========================================================

DATA_DIR = ".data"
BUILD_FILE = "build.json"
BUILD_FORMAT = "autorig_build"
LATEST = "latest"
VERSION_INFO_FILE = "version_info.json"
_VERSION_PATTERN = re.compile(r"^v(\d{3,})$")


def _hide(path):
    """Hidden attribute on Windows (a '.name' folder is already hidden elsewhere)."""

    if os.name != "nt":
        return

    try:
        import ctypes
        ctypes.windll.kernel32.SetFileAttributesW(str(path), 0x02)
    except Exception:
        pass


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


class DataFolder(object):

    """Character folder: initialized by a hidden .data/build.json, one versioned sub folder per data type."""

    def __init__(self, path):
        self.path = os.path.normpath(path) if path else ""

    def __repr__(self):
        return f"<DataFolder {self.path} ({'initialized' if self.is_initialized() else 'not initialized'})>"

    # ------------------------------------------------------
    # INIT / BUILD FILE
    # ------------------------------------------------------

    @property
    def data_dir(self):
        return os.path.join(self.path, DATA_DIR)

    @property
    def build_path(self):
        return os.path.join(self.data_dir, BUILD_FILE)

    def exists(self):
        return bool(self.path) and os.path.isdir(self.path)

    @property
    def name(self):
        """Character name of build.json (files are exported '<name>.<type>.json'), else the folder name."""

        try:
            return self.load_build().get("name") or os.path.basename(self.path)
        except Exception:
            return os.path.basename(self.path)

    def is_initialized(self):
        return self.exists() and os.path.isfile(self.build_path)

    def initialize(self, name=None, config=None):
        """Create <folder>/.data (hidden) + build.json. Already initialized: build.json kept. Returns it."""

        if not self.path:
            raise ValueError("Pas de dossier.")

        if not os.path.isdir(self.path):
            os.makedirs(self.path)

        if not os.path.isdir(self.data_dir):
            os.makedirs(self.data_dir)
            _hide(self.data_dir)

        self.ensure_type_dirs()

        if self.is_initialized():
            return self.load_build()

        build = {
            "format": BUILD_FORMAT,
            "version": FILE_VERSION,
            "name": name or os.path.basename(self.path),
            "created": _now(),
            "updated": _now(),
            "data_types": list(DATA_TYPES),
            "config": config or {},
        }

        self._write_build(build)
        return build

    def load_build(self):
        """Content of build.json (raises if the folder is not initialized)."""

        if not self.is_initialized():
            raise RuntimeError(f"'{self.path}' n'est pas initialisé (pas de {DATA_DIR}/{BUILD_FILE}).")

        with open(self.build_path, "r", encoding="utf-8") as file:
            build = json.load(file)

        if not isinstance(build, dict) or build.get("format") != BUILD_FORMAT:
            raise ValueError(f"{self.build_path} n'est pas un build.json valide.")

        return build

    def save_build(self, config=None, **fields):
        """Update build.json: its 'config' (build tab settings) and / or other fields ('name'...)."""

        build = self.load_build()

        if config is not None:
            build["config"] = config

        build.update(fields)
        build["updated"] = _now()

        self._write_build(build)
        return build

    def _write_build(self, build):
        with open(self.build_path, "w", encoding="utf-8") as file:
            json.dump(build, file, indent=2)

    # ------------------------------------------------------
    # VERSIONS
    # ------------------------------------------------------

    def type_dir(self, key):
        """<folder>/.data/<type>: the versions of a data type live in the hidden data folder."""

        return os.path.join(self.data_dir, key)

    def legacy_type_dir(self, key):
        """Old location <folder>/<type> (before the type folders moved into .data)."""

        return os.path.join(self.path, key)

    def list_versions(self, key):
        """Version folders of a data type, oldest first: ['v001', 'v002', ...]."""

        directory = self.type_dir(key)

        if not self.path or not os.path.isdir(directory):
            return []

        versions = [name for name in os.listdir(directory)
                    if _VERSION_PATTERN.match(name) and os.path.isdir(os.path.join(directory, name))]

        return sorted(versions, key=lambda name: int(_VERSION_PATTERN.match(name).group(1)))

    def latest_version(self, key):
        versions = self.list_versions(key)
        return versions[-1] if versions else None

    def resolve_version(self, key, version):
        return self.latest_version(key) if version in (None, "", LATEST) else version

    def version_dir(self, key, version=LATEST):
        version = self.resolve_version(key, version)
        return os.path.join(self.type_dir(key), version) if version else None

    def next_version(self, key):
        latest = self.latest_version(key)
        number = int(_VERSION_PATTERN.match(latest).group(1)) + 1 if latest else 1
        return f"v{number:03d}"

    def list_version_files(self, key, version=LATEST):
        """.json files (full paths, sorted) of a version, version_info.json excluded."""

        directory = self.version_dir(key, version)

        if not directory or not os.path.isdir(directory):
            return []

        return sorted(
            os.path.join(directory, name) for name in os.listdir(directory)
            if get_type(key).is_data_file(name)
        )

    def version_info(self, key, version=LATEST):
        directory = self.version_dir(key, version)
        path = os.path.join(directory, VERSION_INFO_FILE) if directory else None

        if not path or not os.path.isfile(path):
            return {}

        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, ValueError):
            return {}

    def overview(self):
        """
        Everything stored, for the Data panel:
        {type: [{"version", "info", "files": [path]}]} newest version first.
        """

        return {
            key: [
                {"version": version, "info": self.version_info(key, version), "files": self.list_version_files(key, version)}
                for version in reversed(self.list_versions(key))
            ]
            for key in DATA_TYPES
        }

    def read_version(self, key, version=LATEST, names=None):
        """DataFile instances of a version ('names' = only those file names)."""

        cls = get_type(key)

        return [
            cls.read(path) for path in self.list_version_files(key, version)
            if names is None or os.path.basename(path) in names
        ]

    # ------------------------------------------------------
    # EXPORT
    # ------------------------------------------------------

    def ensure_type_dirs(self):
        """
        One folder per data type: <folder>/.data/<type> (created when missing). An old
        <folder>/<type> holding versions is moved there when the new one is still empty.
        Returns the moved types.
        """

        moved = []

        for key in DATA_TYPES:
            directory = self.type_dir(key)
            legacy = self.legacy_type_dir(key)

            empty = not os.path.isdir(directory) or not os.listdir(directory)
            has_versions = os.path.isdir(legacy) and any(_VERSION_PATTERN.match(name) for name in os.listdir(legacy))

            if empty and has_versions:
                if os.path.isdir(directory):
                    os.rmdir(directory)

                shutil.move(legacy, directory)
                moved.append(key)

            elif empty and os.path.isdir(legacy) and not os.listdir(legacy):
                os.rmdir(legacy)        # empty folder created by an older initialize

            if not os.path.isdir(directory):
                os.makedirs(directory)

        return moved

    def import_dir(self, key):
        """Where to look for a '<key>' file: its latest version folder, else <folder>/<key>."""

        directory = self.version_dir(key, LATEST)

        if directory and os.path.isdir(directory):
            return directory

        return self.type_dir(key)

    def prepare_version(self, key):
        """Create the next (empty) version folder of 'key'. Returns (version, directory, default file path)."""

        if not self.is_initialized():
            raise RuntimeError("Initialise d'abord le dossier.")

        self.ensure_type_dirs()

        version = self.next_version(key)
        directory = os.path.join(self.type_dir(key), version)
        os.makedirs(directory)

        return version, directory, os.path.join(directory, get_type(key).file_name(self.name))

    def version_of_path(self, key, path):
        """Version name if 'path' is a file directly inside a version folder of 'key', else None."""

        directory = os.path.normcase(os.path.normpath(os.path.dirname(path or "")))
        type_dir = os.path.normcase(os.path.normpath(self.type_dir(key)))

        if os.path.dirname(directory) != type_dir:
            return None

        name = os.path.basename(os.path.dirname(os.path.normpath(path)))
        return name if _VERSION_PATTERN.match(name) else None

    def finalize_version(self, key, version, data, context=None, comment=""):

        """
        Write / update version_info.json of a version after its data file(s): 'data' is a DataFile or a
        list of them (one entry each, by file name). Entries of files written earlier in the same version
        (ex: facial.guides.json, then body.guides.json) are kept: the info always covers every file.
        """

        directory = os.path.join(self.type_dir(key), version)
        cls = get_type(key)
        datas = [item for item in (data if isinstance(data, (list, tuple)) else [data]) if item is not None]

        info = self.version_info(key, version) or {}
        entries = dict(info.get("entries") or {})

        for item in datas:
            entry = dict(item.info())
            entry["date"] = _now()
            entry["scene"] = _scene_name()

            if comment:
                entry["comment"] = comment

            entries[os.path.basename(item.path)] = entry

        # Only the files still in the folder (a file removed by hand loses its entry).
        files = sorted(name for name in os.listdir(directory) if cls.is_data_file(name))
        entries = {name: entries[name] for name in files if name in entries}

        comments = [entries[name].get("comment") for name in files if entries.get(name, {}).get("comment")]
        rig_names = [entries[name].get("rig_name") for name in files if entries.get(name, {}).get("rig_name")]

        info.update({
            "data_type": key,
            "version": version,
            "date": _now(),
            "scene": _scene_name(),
            "rig_data": (context or {}).get("rig_data") if not rig_names else None,
            "rig_names": rig_names,
            "files": files,
            "entries": entries,
            "summary": " | ".join(
                f"{name} : {entries[name]['summary']}" if len(files) > 1 else entries[name]["summary"]
                for name in files if name in entries
            ),
            "comment": " | ".join(dict.fromkeys(comments)) if comments else (comment or info.get("comment", "")),
        })

        with open(os.path.join(directory, VERSION_INFO_FILE), "w", encoding="utf-8") as file:
            json.dump(info, file, indent=2)

        return info

    def discard_version(self, key, version):
        """Remove a prepared version folder if it holds no data file (cancelled / failed export)."""

        directory = os.path.join(self.type_dir(key), version)

        if not os.path.isdir(directory):
            return False

        if any(get_type(key).is_data_file(name) for name in os.listdir(directory)):
            return False

        self._remove_dir(directory)
        return True

    def export(self, key, context=None, comment="", data=None, version=None):

        """
        Export the scene data of 'key' (or the DataFile(s) 'data') into a NEW version folder, or into the
        existing 'version' (ex: body added next to facial). Every DataFile of cls.from_scene_all(context)
        is written: <folder>/.data/<key>/vNNN/<data.default_name(build name)>.<key>.<ext>, then
        version_info.json is updated. Returns ([DataFile], version).
        A new version folder is removed if the export fails.
        """

        cls = get_type(key)
        context = context or {}

        if version:
            directory = os.path.join(self.type_dir(key), version)

            if not os.path.isdir(directory):
                raise ValueError(f"Version '{version}' introuvable pour '{key}'.")

            created = False
        else:
            version, directory, _ = self.prepare_version(key)
            created = True

        try:
            if data is None:
                datas = cls.from_scene_all(context)
            else:
                datas = list(data) if isinstance(data, (list, tuple)) else [data]

            used = set()

            for item in datas:
                file_name = cls.file_name(item.default_name(self.name))

                # Two datas with the same name in one export: keep both.
                base, index = file_name, 2
                while file_name in used:
                    file_name = base.replace(cls.extension(), f"_{index}{cls.extension()}")
                    index += 1

                used.add(file_name)
                item.write(os.path.join(directory, file_name))
        except Exception:
            if created:
                self._remove_dir(directory)
            raise

        self.finalize_version(key, version, datas, context=context, comment=comment)

        return datas, version

    @staticmethod
    def _remove_dir(directory):
        try:
            for name in os.listdir(directory):
                os.remove(os.path.join(directory, name))
            os.rmdir(directory)
        except OSError:
            pass


def _scene_name():
    try:
        import maya.cmds as cmds
        return cmds.file(query=True, sceneName=True) or ""
    except Exception:
        return ""
