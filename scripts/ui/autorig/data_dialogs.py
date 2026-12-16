import json
import os

from PySide6 import QtWidgets, QtCore

from ...core import log
from ...core.utilities import data_utilities as dataU

from importlib import reload

reload(dataU)


# ==========================================================
# DATA FILE DIALOGS (shared by every import / export panel)
# ==========================================================
#
#   The current build folder is the one of the Build tab. When it is initialized, the file dialogs
#   of the tabs open in the folder of their data type:
#
#       export  -> latest version exists: 'add to vNNN' (ex: body next to facial) or 'new version';
#                  default path <folder>/.data/<type>/vNNN/<name>.<type>.json. Saved in ANY version folder
#                  of the type = versioned export (version_info.json updated, every file kept);
#                  elsewhere / cancelled = the prepared empty version folder is removed.
#       import  -> the latest version folder of the type (else <folder>/.data/<type>).
#
#       target = ask_export(self, dataU.SkinData, "hero", "Export Skin")
#       if target:
#           target.commit(dataU.SkinData.from_scene(...))      # or target.cancel() on error
#
#       path = ask_import(self, dataU.SkinData, "Import Skin")
#
# ==========================================================

SETTINGS_KEY = "buildConfig"


def current_folder():
    """DataFolder of the Build tab when it is initialized (type folders ensured), else None."""

    try:
        config = json.loads(QtCore.QSettings("AlexisTools", "AutoRig").value(SETTINGS_KEY, "") or "{}")
    except (TypeError, ValueError):
        return None

    folder = dataU.DataFolder(config.get("folder") or "")

    if not folder.is_initialized():
        return None

    try:
        folder.ensure_type_dirs()
    except OSError:
        pass

    return folder


def character_name(fallback=None):
    """Name of the build (files '<name>.<type>.json') when a build folder is set, else 'fallback'."""

    folder = current_folder()
    return folder.name if folder else fallback


class ExportTarget(object):

    """Path chosen for an export; commit(data) writes it (+ version_info when it is a build version)."""

    def __init__(self, cls, path, folder=None, version=None):
        self.cls = cls
        self.path = path
        self.folder = folder
        self.version = version

    def saved_version(self):
        """Version folder the chosen path is in (prepared one or any other), else None."""

        return self.folder.version_of_path(self.cls.KEY, self.path) if self.folder else None

    def commit(self, data, comment="", context=None):
        """
        Write 'data' to the path. In a version folder of the build: its version_info.json is
        updated (the other files of the version keep their entry). The prepared version is
        removed when it was not used.
        """

        try:
            data.write(self.path)
        except Exception:
            self.cancel()
            raise

        version = self.saved_version()

        if version:
            self.folder.finalize_version(self.cls.KEY, version, data, context=context, comment=comment)
            log.info(f"{self.cls.LABEL} : {os.path.basename(self.path)} -> version {version} du build '{self.folder.name}'.")

        if version != self.version:
            self.cancel()

        return self.path

    def cancel(self):
        """Remove the prepared version folder if nothing was saved in it."""

        if self.folder and self.version:
            self.folder.discard_version(self.cls.KEY, self.version)


def ask_export(parent, cls, name=None, title=None):

    """
    Save dialog for a 'cls' file (DataFile subclass). Build folder initialized: starts in a new
    version folder of the type, default '<build name>.<type>.json'. Returns an ExportTarget, or None.
    """

    folder = current_folder()
    version = None
    default = cls.file_name(name)

    if folder:
        latest = folder.latest_version(cls.KEY)
        target = "new"

        if latest:
            target = _ask_version(parent, cls, folder, latest)

            if target is None:
                return None

        try:
            if target == "new":
                version, directory, _ = folder.prepare_version(cls.KEY)
            else:
                version, directory = latest, folder.version_dir(cls.KEY, latest)

            default = os.path.join(directory, cls.file_name(name or folder.name))
        except Exception as error:
            log.warning(f"Version de build impossible : {error}")
            folder, version = None, None

        if target != "new":
            version = None      # existing version: nothing to clean up on cancel

    path, _ = QtWidgets.QFileDialog.getSaveFileName(parent, title or f"Export {cls.LABEL}", default, cls.file_filter())

    target = ExportTarget(cls, path, folder, version)

    if not path:
        target.cancel()
        return None

    return target


def _ask_version(parent, cls, folder, latest):
    """'add' (to the latest version) / 'new' (next version) / None (cancelled)."""

    files = [os.path.basename(path) for path in folder.list_version_files(cls.KEY, latest)]

    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle(f"Export {cls.LABEL}")
    box.setText(f"Exporter dans quelle version de '{cls.LABEL}' ?")
    box.setInformativeText(f"{latest} contient : {', '.join(files) or '(vide)'}")

    add_button = box.addButton(f"Ajouter à {latest}", QtWidgets.QMessageBox.AcceptRole)
    new_button = box.addButton(f"Nouvelle version ({folder.next_version(cls.KEY)})", QtWidgets.QMessageBox.AcceptRole)
    box.addButton(QtWidgets.QMessageBox.Cancel)
    box.setDefaultButton(new_button)

    box.exec()
    clicked = box.clickedButton()

    if clicked is add_button:
        return "add"
    if clicked is new_button:
        return "new"

    return None


def ask_import(parent, cls, title=None, multiple=False):

    """
    Open dialog for 'cls' files, starting in the latest version folder of the type when a build
    folder is set. Returns a path ('' if cancelled), or a list with 'multiple'.
    """

    folder = current_folder()
    start = folder.import_dir(cls.KEY) if folder else ""
    title = title or f"Import {cls.LABEL}"

    if multiple:
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(parent, title, start, cls.file_filter())
        return paths

    path, _ = QtWidgets.QFileDialog.getOpenFileName(parent, title, start, cls.file_filter())
    return path
