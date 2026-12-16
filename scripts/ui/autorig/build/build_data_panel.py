import os

from PySide6 import QtWidgets, QtCore, QtGui

from ....core import log
from ....core.utilities import build_utilities as buildU
from ....core.utilities import data_utilities as dataU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(dataU)
reload(buildU)
reload(sceneU)


ROLE_KIND = QtCore.Qt.UserRole          # "type" / "version" / "file"
ROLE_KEY = QtCore.Qt.UserRole + 1       # data type
ROLE_VALUE = QtCore.Qt.UserRole + 2     # version name / file path


# ==========================================================
# BUILD DATA PANEL
# ==========================================================

class BuildDataPanel(QtWidgets.QWidget):

    """
    Data of the build folder by type: type -> versions (date, summary, comment) -> '<name>.<type>.json'.
    Import a file, use a version in the build, inspect a file, open its folder.
    """

    useVersionRequested = QtCore.Signal(str, str)      # type, version
    dataImported = QtCore.Signal(str)                   # type

    def __init__(self, folder_getter, context_getter=None, parent=None):
        super().__init__(parent)

        self.folder_getter = folder_getter
        self.context_getter = context_getter or (lambda: {})

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.title = QtWidgets.QLabel("DATA")
        self.title.setStyleSheet("font-weight: bold;")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)

        self.folder_label = QtWidgets.QLabel("")
        self.folder_label.setWordWrap(True)
        self.folder_label.setStyleSheet("color: #888;")

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search (file, comment...)")
        self.search_field.setClearButtonEnabled(True)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Data", "Date", "Summary"])
        self.tree.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.setAlternatingRowColors(True)
        self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)

        self.import_button = QtWidgets.QPushButton("Import")
        self.import_button.setToolTip("Importe les fichiers sélectionnés (ou tous les fichiers des versions sélectionnées).")
        self.use_button = QtWidgets.QPushButton("Use In Build")
        self.use_button.setToolTip("Règle l'étape du build sur la version sélectionnée.")
        self.inspect_button = QtWidgets.QPushButton("Inspect")
        self.inspect_button.setToolTip("Lit le fichier sélectionné et affiche son contenu.")
        self.open_button = QtWidgets.QPushButton("Open Folder")

        self.details_label = QtWidgets.QLabel("")
        self.details_label.setWordWrap(True)
        self.details_label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.refresh_button)
        layout.addLayout(header)

        layout.addWidget(self.folder_label)
        layout.addWidget(self.search_field)
        layout.addWidget(self.tree, 1)

        buttons = QtWidgets.QGridLayout()
        buttons.addWidget(self.import_button, 0, 0)
        buttons.addWidget(self.use_button, 0, 1)
        buttons.addWidget(self.inspect_button, 1, 0)
        buttons.addWidget(self.open_button, 1, 1)
        layout.addLayout(buttons)

        layout.addWidget(self.details_label)

    def create_connections(self):

        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.search_field.textChanged.connect(lambda text: self.apply_search())
        self.tree.itemSelectionChanged.connect(lambda: self.selection_changed())
        self.tree.itemDoubleClicked.connect(lambda item, column: self.inspect(item))
        self.tree.customContextMenuRequested.connect(lambda pos: self.show_context_menu(pos))

        self.import_button.clicked.connect(lambda: self.import_selected())
        self.use_button.clicked.connect(lambda: self.use_selected())
        self.inspect_button.clicked.connect(lambda: self.inspect(self.tree.currentItem()))
        self.open_button.clicked.connect(lambda: self.open_selected())

    # ------------------------------------------------------
    # TREE
    # ------------------------------------------------------

    def folder(self):
        return self.folder_getter() or ""

    def refresh(self):
        """
        Rebuild the tree from the folder. Fold state kept: types and versions open before the
        refresh are reopened if they still exist (first fill: types open, versions closed).
        """

        folder = self.folder()
        had_items = self.tree.topLevelItemCount() > 0
        expanded = set()
        expanded_versions = set()

        for i in range(self.tree.topLevelItemCount()):
            type_item = self.tree.topLevelItem(i)

            if type_item.isExpanded():
                expanded.add(type_item.data(0, ROLE_KEY))

            for j in range(type_item.childCount()):
                version_item = type_item.child(j)
                if version_item.isExpanded():
                    expanded_versions.add((version_item.data(0, ROLE_KEY), version_item.data(0, ROLE_VALUE)))

        self.tree.clear()
        self.details_label.setText("")

        if not buildU.is_initialized(folder):
            self.folder_label.setText("Dossier de build non initialisé." if folder else "Pas de dossier de build.")
            self.update_buttons()
            return

        data_folder = dataU.DataFolder(folder)
        self.folder_label.setText(f"{data_folder.name}  -  {folder}")

        for key, versions in data_folder.overview().items():
            cls = dataU.get_type(key)

            type_item = QtWidgets.QTreeWidgetItem([f"{cls.LABEL}  ({len(versions)})", "", cls.DESCRIPTION])
            type_item.setData(0, ROLE_KIND, "type")
            type_item.setData(0, ROLE_KEY, key)
            font = type_item.font(0)
            font.setBold(True)
            type_item.setFont(0, font)
            self.tree.addTopLevelItem(type_item)

            for index, entry in enumerate(versions):
                info = entry["info"]
                label = entry["version"] + ("  (latest)" if index == 0 else "")

                version_item = QtWidgets.QTreeWidgetItem([label, (info.get("date") or "").replace("T", " "), info.get("summary", "")])
                version_item.setData(0, ROLE_KIND, "version")
                version_item.setData(0, ROLE_KEY, key)
                version_item.setData(0, ROLE_VALUE, entry["version"])

                tooltip = [f"{entry['version']}  {info.get('date', '')}", info.get("summary", "")]
                if info.get("comment"):
                    tooltip.append(f"Comment : {info['comment']}")
                    version_item.setText(2, f"{info.get('summary', '')}  -  {info['comment']}")
                if info.get("scene"):
                    tooltip.append(f"Scene : {info['scene']}")
                version_item.setToolTip(0, "\n".join(line for line in tooltip if line))

                type_item.addChild(version_item)

                for path in entry["files"]:
                    file_item = QtWidgets.QTreeWidgetItem([os.path.basename(path), "", ""])
                    file_item.setData(0, ROLE_KIND, "file")
                    file_item.setData(0, ROLE_KEY, key)
                    file_item.setData(0, ROLE_VALUE, path)
                    file_item.setToolTip(0, path)

                    if cls.name_from_file(path) is None:
                        file_item.setForeground(0, QtGui.QBrush(QtGui.QColor("#e0a458")))
                        file_item.setToolTip(0, f"{path}\n(nom attendu : <name>{cls.extension()})")

                    version_item.addChild(file_item)

                version_item.setExpanded((key, entry["version"]) in expanded_versions)

            # Every type closed by the user stays closed (first fill: all open).
            type_item.setExpanded(key in expanded or not had_items)

        self.apply_search()
        self.update_buttons()

    def apply_search(self):
        text = self.search_field.text().strip().lower()

        for i in range(self.tree.topLevelItemCount()):
            type_item = self.tree.topLevelItem(i)

            for j in range(type_item.childCount()):
                version_item = type_item.child(j)
                version_text = " ".join(version_item.text(c) for c in range(3)).lower()
                version_match = not text or text in version_text
                any_file = False

                for k in range(version_item.childCount()):
                    file_item = version_item.child(k)
                    match = version_match or text in file_item.text(0).lower()
                    file_item.setHidden(not match)
                    any_file = any_file or match

                version_item.setHidden(not (version_match or any_file))

                if text and any_file:
                    version_item.setExpanded(True)

    def selected(self, kinds=("file", "version")):
        return [item for item in self.tree.selectedItems() if item.data(0, ROLE_KIND) in kinds]

    def selection_changed(self):
        self.update_buttons()

        item = self.tree.currentItem()

        if item is None:
            self.details_label.setText("")
        elif item.data(0, ROLE_KIND) == "file":
            self.details_label.setText(item.data(0, ROLE_VALUE))
        elif item.data(0, ROLE_KIND) == "version":
            self.details_label.setText(item.toolTip(0))
        else:
            self.details_label.setText(item.text(2))

    def update_buttons(self):
        items = self.selected()
        current = self.tree.currentItem()
        kind = current.data(0, ROLE_KIND) if current else None

        self.import_button.setEnabled(bool(items))
        self.use_button.setEnabled(kind in ("version", "file"))
        self.inspect_button.setEnabled(kind == "file")
        self.open_button.setEnabled(current is not None)

    def show_context_menu(self, position):
        item = self.tree.itemAt(position)

        if not item:
            return

        menu = QtWidgets.QMenu(self.tree)
        kind = item.data(0, ROLE_KIND)

        if kind in ("file", "version"):
            menu.addAction("Import").triggered.connect(lambda: self.import_selected())
            menu.addAction("Use In Build").triggered.connect(lambda: self.use_selected())

        if kind == "file":
            menu.addAction("Inspect").triggered.connect(lambda: self.inspect(item))

        menu.addAction("Open Folder").triggered.connect(lambda: self.open_selected())
        menu.exec(self.tree.viewport().mapToGlobal(position))

    # ------------------------------------------------------
    # ACTIONS
    # ------------------------------------------------------

    def item_files(self, item):
        """Files of an item: the file itself, or every file of a version."""

        if item.data(0, ROLE_KIND) == "file":
            return [item.data(0, ROLE_VALUE)]

        return [item.child(i).data(0, ROLE_VALUE) for i in range(item.childCount())]

    def import_selected(self):
        """Import the selected files (each with its DataFile class), one undo chunk per type."""

        files = {}

        for item in self.selected():
            for path in self.item_files(item):
                files.setdefault(item.data(0, ROLE_KEY), [])

                if path not in files[item.data(0, ROLE_KEY)]:
                    files[item.data(0, ROLE_KEY)].append(path)

        if not files:
            log.warning("Sélectionne des fichiers ou des versions.")
            return

        context = dict(self.context_getter() or {})

        for key in buildU.STEP_KEYS:
            if key not in files:
                continue

            label = dataU.get_type(key).LABEL

            try:
                with sceneU.undo_chunk(f"Import {label}"):
                    text, context = buildU.run_step(key, files[key], context)
            except Exception as error:
                log.error(f"Import {label} : {error}")
                continue

            log.success(f"Import {label} : {text}")
            self.dataImported.emit(key)

    def use_selected(self):
        item = self.tree.currentItem()

        if not item or item.data(0, ROLE_KIND) not in ("version", "file"):
            return

        if item.data(0, ROLE_KIND) == "file":
            item = item.parent()

        self.useVersionRequested.emit(item.data(0, ROLE_KEY), item.data(0, ROLE_VALUE))

    def inspect(self, item):
        """Read the file with its DataFile class and show what it holds."""

        if not item or item.data(0, ROLE_KIND) != "file":
            return

        path = item.data(0, ROLE_VALUE)

        try:
            data = dataU.read(path, key=item.data(0, ROLE_KEY))
        except Exception as error:
            self.details_label.setText(f"✗ {error}")
            return

        lines = [f"{type(data).__name__}  -  {data.summary()}", path]

        for attr in ("modules", "controls", "nodes", "meshes", "names"):
            getter = getattr(data, attr, None)

            if callable(getter):
                values = [value.get("node") if isinstance(value, dict) else value for value in getter()]
                shown = ", ".join(str(value) for value in values[:15])
                lines.append(shown + (f" ... (+{len(values) - 15})" if len(values) > 15 else ""))
                break

        self.details_label.setText("\n".join(lines))

    def open_selected(self):
        item = self.tree.currentItem()
        folder = self.folder()

        if item is None:
            directory = folder
        elif item.data(0, ROLE_KIND) == "file":
            directory = os.path.dirname(item.data(0, ROLE_VALUE))
        elif item.data(0, ROLE_KIND) == "version":
            directory = buildU.version_dir(folder, item.data(0, ROLE_KEY), item.data(0, ROLE_VALUE))
        else:
            directory = dataU.DataFolder(folder).type_dir(item.data(0, ROLE_KEY))

        if directory and os.path.isdir(directory):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(directory))
        else:
            log.warning("Dossier introuvable (aucune version exportée ?).")
