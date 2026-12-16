from PySide6 import QtWidgets, QtCore

from importlib import reload

from ....core import log
from ....core.utilities import guide_utilities as guideU
from ....core.utilities import scene_utilities as sceneU
from ....core.autorig.build import mainbuild, postbuild
from ....core.autorig.build import prebuild
from ....core.autorig.modules import registry
from ....core.autorig.modules import module_clipboard
reload(module_clipboard)
reload(mainbuild)
reload(postbuild)
reload(prebuild)
reload(registry)
reload(guideU)
reload(sceneU)


class MainPanel(QtWidgets.QFrame):

    guideSelected = QtCore.Signal(object)
    rigDataChanged = QtCore.Signal(object)

    CONTEXT_MENU_ACTIONS = {
        "Select Root": "context_select_root",
        "Rename...": "context_rename",
        "Duplicate": "context_duplicate",
        "Create Mirror": "context_mirror",
        "Delete": "context_delete",
    }

    MULTI_CONTEXT_MENU_ACTIONS = {
        "Select Roots": "context_select_roots_multi",
        "Duplicate": "context_duplicate_multi",
        "Create Mirror": "context_mirror_multi",
        "Delete": "context_delete_multi",
    }

    def __init__(self, parent=None):
        """Initialize the main panel and refresh its content."""
        super().__init__(parent)

        self.data_rig = None
        self.settings = QtCore.QSettings("AlexisTools", "AutoRig")

        self.build_widgets()
        self.build_layout()
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):
        """Create all widgets used by the main panel."""

        self.title = QtWidgets.QLabel("GUIDES DATAS")

        self.rig_combo = QtWidgets.QComboBox()
        self.rig_combo.setFixedHeight(32)

        combo_font = self.rig_combo.font()
        combo_font.setPointSize(10)
        self.rig_combo.setFont(combo_font)

        self.build_button = QtWidgets.QPushButton("Build")
        self.build_button.setFixedSize(80, 32)

        button_font = self.build_button.font()
        button_font.setPointSize(10)
        self.build_button.setFont(button_font)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)
        self.refresh_button.setToolTip("Recharge la liste des guides data.")

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search...")
        self.search_field.setClearButtonEnabled(True)
        self.search_field.setFixedHeight(26)

        self.tree.setIndentation(16)
        self.tree.setRootIsDecorated(True)
        self.tree.setItemsExpandable(True)

        self.select_from_scene_button = QtWidgets.QPushButton("Select From Scene")
        self.select_from_scene_button.setFixedHeight(32)
        self.select_from_scene_button.setFont(button_font)

    def build_layout(self):
        """Build the main panel layout."""

        rig_layout = QtWidgets.QHBoxLayout()
        rig_layout.setContentsMargins(0, 0, 0, 0)
        rig_layout.setSpacing(4)

        rig_layout.addWidget(self.rig_combo)
        rig_layout.addWidget(self.build_button)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.refresh_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addLayout(header)
        layout.addLayout(rig_layout)
        layout.addWidget(self.search_field)
        layout.addWidget(self.tree)
        layout.addWidget(self.select_from_scene_button)

        self.search_field.textChanged.connect(self.apply_search)

        self.rig_combo.currentIndexChanged.connect(self.rig_changed)
        self.build_button.clicked.connect(self.build_rig)
        self.refresh_button.clicked.connect(self.refresh_outliner)
        self.tree.itemSelectionChanged.connect(self.select_in_maya)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.select_from_scene_button.clicked.connect(self.select_from_scene)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def rig_changed(self):
        """Update the selected rig data and refresh the outliner."""
        self.data_rig = self.rig_combo.currentData()

        self.settings.setValue("lastRigData", self.data_rig)

        self.refresh_outliner()

        self.rigDataChanged.emit(self.data_rig)

    def refresh(self):
        """Refresh the rig combo box and guide outliner."""
        self.refresh_combo()
        self.refresh_outliner()

    def refresh_combo(self):
        """Refresh the rig data combo box from Maya network nodes."""
        self.rig_combo.blockSignals(True)

        self.rig_combo.clear()
        self.rig_combo.addItem("All Guides", None)

        for rig in guideU.list_rig_data():
            self.rig_combo.addItem(rig, rig)

        last_rig = self.settings.value("lastRigData")
        index = self.rig_combo.findData(last_rig) if last_rig else -1

        if index != -1:
            self.rig_combo.setCurrentIndex(index)

        self.rig_combo.blockSignals(False)

        self.data_rig = self.rig_combo.currentData()

    def refresh_outliner(self):
        """Refresh the guide hierarchy displayed in the outliner."""

        self.tree.setUpdatesEnabled(False)

        try:
            collapsed = self.get_collapsed_guides()

            self.tree.clear()

            rig = self.data_rig

            guides = guideU.list_modules(rig)


            self.list_guides_data = guides

            items = {}

            for guide in guides:
                item = QtWidgets.QTreeWidgetItem([guide])
                item.setData(0, QtCore.Qt.UserRole, guide)
                items[guide] = item

            parents = guideU.module_parents(guides)

            for guide in guides:
                parent = parents.get(guide)

                if parent:
                    items[parent].addChild(items[guide])
                else:
                    self.tree.addTopLevelItem(items[guide])

            self.tree.expandAll()

            for guide in collapsed:
                if guide in items:
                    items[guide].setExpanded(False)

            self.apply_search()
        finally:
            self.tree.setUpdatesEnabled(True)

    def get_collapsed_guides(self):
        """guide_data names of the items currently collapsed (with children) in the tree."""

        collapsed = set()
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]

        while stack:
            item = stack.pop()

            if item.childCount() and not item.isExpanded():
                collapsed.add(item.data(0, QtCore.Qt.UserRole))

            stack.extend(item.child(i) for i in range(item.childCount()))

        return collapsed

    def apply_search(self, text=None):
        """
        Show only the items whose name contains the search text (case insensitive),
        with their parents (hierarchy kept) and their children. Empty = show all.
        """

        text = (self.search_field.text() if text is None else text).strip().lower()

        def filter_item(item, parent_match=False):
            match = parent_match or not text or text in item.text(0).lower()
            child_visible = False

            for i in range(item.childCount()):
                if filter_item(item.child(i), match):
                    child_visible = True

            visible = match or child_visible
            item.setHidden(not visible)

            if text and child_visible:
                item.setExpanded(True)

            return visible

        for i in range(self.tree.topLevelItemCount()):
            filter_item(self.tree.topLevelItem(i))

    def select_rig_data(self, rig_data):
        """Select a rig data node in the rig combo box."""
        index = self.rig_combo.findData(f"{rig_data}_RIG_DATA")

        if index == -1:
            return False

        self.rig_combo.setCurrentIndex(index)
        return True

    def has_guide(self, guide_name):
        """True if a tree item holds the guide data 'guide_name' (no Maya query)."""

        if not guide_name:
            return False

        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]

        while stack:
            item = stack.pop()

            if item.data(0, QtCore.Qt.UserRole) == guide_name:
                return True

            stack.extend(item.child(i) for i in range(item.childCount()))

        return False

    def select_guide(self, guide_name):
        """Select and reveal a guide in the outliner by its name."""

        if not guide_name:
            return False

        def find_item(parent_item):
            for i in range(parent_item.childCount()):
                item = parent_item.child(i)
                data = item.data(0, QtCore.Qt.UserRole)

                if data == guide_name:
                    return item

                result = find_item(item)

                if result:
                    return result

            return None

        target = None

        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.data(0, QtCore.Qt.UserRole) == guide_name:
                target = item
                break

            target = find_item(item)

            if target:
                break

        if not target:
            return False

        self.tree.setCurrentItem(target)
        self.tree.scrollToItem(
            target,
            QtWidgets.QAbstractItemView.PositionAtCenter
        )

        return True

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def build_rig(self):
        """Build the currently selected rig."""

        rig_data = self.rig_combo.currentData()

        if not rig_data:
            print("Aucun RIG_DATA sélectionné.")
            return

        prebuild_rig = prebuild.PreBuild(rig_data)
        mainbuild.MainBuild(prebuild_rig.hierarchy_data)
        postbuild.PostBuild(rig_data)

        log.success(f"Build Rig : {rig_data}")

    def select_in_maya(self):
        """Select the guide root(s) in Maya. Settings only shown for a single selection."""

        items = self.tree.selectedItems()

        if not items:
            return

        if len(items) == 1:

            data = items[0].data(0, QtCore.Qt.UserRole)

            self.guideSelected.emit(data)
            sceneU.select([guideU.root_or_module(data)])

            return

        targets = [
            guideU.root_or_module(item.data(0, QtCore.Qt.UserRole))
            for item in items if item.data(0, QtCore.Qt.UserRole)
        ]

        if targets:
            sceneU.select(targets)

        self.guideSelected.emit(None)

    def select_from_scene(self):
        """Select in the tree the guide_data connected to the current Maya selection."""

        selection = sceneU.get_selection(long=False)

        if not selection:
            log.warning("Nothing selected in the scene.")
            return

        data_node = registry.get_base_guides_class().get_data_node(selection[0])

        if not data_node:
            log.warning(f"'{selection[0]}' is not connected to a guide module.")
            return

        if not self.select_guide(data_node):
            log.warning(f"'{data_node}' is not listed in the outliner (check the rig filter).")

    # ------------------------------------------------------
    # CONTEXT MENU
    # ------------------------------------------------------

    def show_context_menu(self, position):
        """Build and show the right-click menu for the selected tree item(s)."""

        items = self.tree.selectedItems()

        if not items:
            item = self.tree.itemAt(position)

            if not item:
                return

            items = [item]

        menu = QtWidgets.QMenu(self.tree)

        if len(items) > 1:

            for label, method_name in self.MULTI_CONTEXT_MENU_ACTIONS.items():

                method = getattr(self, method_name, None)

                if not method:
                    continue

                action = menu.addAction(label)
                action.triggered.connect(
                    lambda checked=False, its=items, m=method: m(its)
                )

        else:

            item = items[0]

            for label, method_name in self.CONTEXT_MENU_ACTIONS.items():

                method = getattr(self, method_name, None)

                if not method:
                    continue

                action = menu.addAction(label)
                action.triggered.connect(
                    lambda checked=False, i=item, m=method: m(i)
                )

        self.add_settings_clipboard_menu(menu, items)
        self.add_move_rig_data_menu(menu, items)

        menu.exec(self.tree.viewport().mapToGlobal(position))

    # ------------------------------------------------------
    # COPY / PASTE SETTINGS
    # ------------------------------------------------------

    def add_settings_clipboard_menu(self, menu, items):

        """
        'Copy Settings' submenu (one module): everything but the General section, one section (Build, Shape,
        Space Switch...), or several picked in a dialog. 'Paste Settings': on every selected module but the
        copied one, only the attributes they have too.
        """

        data_nodes = [item.data(0, QtCore.Qt.UserRole) for item in items]
        data_nodes = [data for data in data_nodes if sceneU.exists(data)]

        if not data_nodes:
            return

        menu.addSeparator()

        copy_menu = menu.addMenu("Copy Settings")

        if len(data_nodes) != 1:
            copy_menu.setEnabled(False)
        else:
            self.fill_copy_settings_menu(copy_menu, data_nodes[0])

        clipboard = module_clipboard.get_clipboard()
        source = clipboard.get("source")
        targets = [data for data in data_nodes if data != source]

        label = "Paste Settings"

        if source:
            label += f"  ({module_clipboard.clipboard_label()} depuis {source.replace('_GUIDE_DATA', '')})"

        if len(targets) > 1:
            label += f"  sur {len(targets)} modules"

        paste_action = menu.addAction(label)
        paste_action.setEnabled(module_clipboard.has_clipboard() and bool(targets))
        paste_action.triggered.connect(lambda checked=False, nodes=targets: self.paste_settings(nodes))

    def fill_copy_settings_menu(self, menu, data_node):

        """'All', one entry per section of the module (attribute count), 'Choose sections...'."""

        sections = module_clipboard.copyable_sections(data_node)

        if not sections:
            menu.addAction("Aucun setting à copier").setEnabled(False)
            return

        count = sum(len(attrs) for _, _, attrs in sections)

        menu.addAction(f"Tout  ({count})").triggered.connect(
            lambda checked=False, node=data_node: self.copy_settings(node)
        )

        menu.addSeparator()

        for key, label, attrs in sections:
            action = menu.addAction(f"{label}  ({len(attrs)})")
            action.setToolTip(", ".join(attrs))
            action.triggered.connect(lambda checked=False, node=data_node, k=key: self.copy_settings(node, [k]))

        menu.addSeparator()

        menu.addAction("Choisir les sections...").triggered.connect(
            lambda checked=False, node=data_node: self.copy_settings_dialog(node)
        )

        # Attribute tooltips of the section entries.
        menu.setToolTipsVisible(True)

    def copy_settings_dialog(self, data_node):

        """Dialog: one checkbox per section of the module, copy the checked ones."""

        sections = module_clipboard.copyable_sections(data_node)

        if not sections:
            return

        dialog = QtWidgets.QDialog(self)
        dialog.setWindowTitle(f"Copy Settings : {data_node.replace('_GUIDE_DATA', '')}")

        layout = QtWidgets.QVBoxLayout(dialog)
        layout.addWidget(QtWidgets.QLabel("Sections à copier :"))

        checks = []

        for key, label, attrs in sections:
            check = QtWidgets.QCheckBox(f"{label}  ({len(attrs)})")
            check.setToolTip(", ".join(attrs))
            layout.addWidget(check)
            checks.append((key, check))

        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return

        chosen = [key for key, check in checks if check.isChecked()]

        if not chosen:
            log.warning("Copy Settings : aucune section cochée.")
            return

        self.copy_settings(data_node, chosen)

    def copy_settings(self, data_node, sections=None):
        """Copy the settings of 'data_node', all or only 'sections' (module_clipboard.copy_settings)."""

        try:
            module_clipboard.copy_settings(data_node, sections=sections)
        except Exception as error:
            log.error(f"Copy Settings : {error}")

    def paste_settings(self, data_nodes):
        """Paste the copied settings on 'data_nodes' (one undo), then refresh the shown settings."""

        reports = sceneU.run_undo("Paste Settings", module_clipboard.paste_settings, data_nodes)

        if not reports:
            return

        # The settings panel shows the selected module: re-read its values.
        items = self.tree.selectedItems()

        if len(items) == 1:
            self.guideSelected.emit(items[0].data(0, QtCore.Qt.UserRole))

    # ------------------------------------------------------
    # MOVE TO RIG DATA
    # ------------------------------------------------------

    def add_move_rig_data_menu(self, menu, items):
        """'Move To Rig Data' submenu: one entry per RIG_DATA of the scene."""

        data_nodes = [item.data(0, QtCore.Qt.UserRole) for item in items]
        data_nodes = [data for data in data_nodes if sceneU.exists(data)]

        if not data_nodes:
            return

        rigs = guideU.list_rig_data()
        current = {rig for data in data_nodes for rig in guideU.connected_rig_data(data)}

        menu.addSeparator()
        submenu = menu.addMenu("Move To Rig Data")

        if not rigs:
            submenu.addAction("No Rig Data in the scene").setEnabled(False)
            return

        for rig in rigs:
            action = submenu.addAction(rig)

            # Already in this rig for every selected module: nothing to move.
            if current == {rig} and all(guideU.connected_rig_data(data) == [rig] for data in data_nodes):
                action.setEnabled(False)

            action.triggered.connect(
                lambda checked=False, nodes=data_nodes, target=rig: self.move_to_rig_data(nodes, target)
            )

        submenu.addSeparator()
        submenu.addAction("None (disconnect)").triggered.connect(
            lambda checked=False, nodes=data_nodes: self.move_to_rig_data(nodes, None)
        )

    def move_to_rig_data(self, data_nodes, target):
        """
        Disconnect each module from its RIG_DATA and connect it to 'target'
        (guide_utilities.move_to_rig_data). target None = only disconnect.
        """

        moved = sceneU.run_undo("Move To Rig Data", guideU.move_to_rig_data, data_nodes, target)

        if not moved:
            return

        log.info(f"{len(moved)} module(s) moved to {target or 'no rig data'}.")

        # Follow the modules into their new rig when the tree is filtered on a rig.
        if target and self.data_rig and self.data_rig != target:
            index = self.rig_combo.findData(target)

            if index != -1:
                self.rig_combo.setCurrentIndex(index)
        else:
            self.refresh_outliner()

        self.select_guides(moved)

    def select_guides(self, data_nodes):
        """Select the tree items of 'data_nodes' (signals blocked: no Maya selection change)."""

        wanted = set(data_nodes)

        self.tree.blockSignals(True)

        try:
            self.tree.clearSelection()
            last = None
            stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]

            while stack:
                item = stack.pop()

                if item.data(0, QtCore.Qt.UserRole) in wanted:
                    item.setSelected(True)
                    last = item

                stack.extend(item.child(i) for i in range(item.childCount()))
        finally:
            self.tree.blockSignals(False)

        if last:
            self.tree.scrollToItem(last, QtWidgets.QAbstractItemView.PositionAtCenter)

    def context_select_root(self, item):
        """Select the module's root guide in the Maya scene."""

        data = item.data(0, QtCore.Qt.UserRole)

        registry.get_base_guides_class().select_root_node(data)

    def context_rename(self, item):
        """Prompt for a new baseName and rename the module accordingly."""

        data = item.data(0, QtCore.Qt.UserRole)

        if not sceneU.exists(data):
            return

        current_name = guideU.get_attribute(data, "baseName") or ""

        new_name, ok = QtWidgets.QInputDialog.getText(
            self,
            "Rename Module",
            "Base Name:",
            text=current_name
        )

        if not ok or not new_name:
            return

        instance = registry.load_guide(data)

        if not instance:
            return

        instance.rename(new_name)

        self.refresh_outliner()
        self.select_guide(instance.data_node)

    def context_duplicate(self, item):
        """Duplicate the module (guides.Guides.duplicate)."""

        data = item.data(0, QtCore.Qt.UserRole)

        if not sceneU.exists(data):
            return

        instance = registry.load_guide(data)

        if not instance:
            return

        duplicated = instance.duplicate()

        if not duplicated:
            return

        self.refresh_outliner()
        self.select_guide(duplicated.data_node)

    def context_mirror(self, item):
        """Create a mirrored duplicate of the module (guides.Guides.create_mirror)."""

        data = item.data(0, QtCore.Qt.UserRole)

        if not sceneU.exists(data):
            return

        instance = registry.load_guide(data)

        if not instance:
            return

        side_map = {"Left": "Right", "Right": "Left"}
        replace_side = side_map.get(instance.side)

        if not replace_side:
            log.warning("Only Left/Right modules can be mirrored.")
            return

        mirrored = instance.create_mirror(replace_side=replace_side)

        if not mirrored:
            return

        self.refresh_outliner()
        self.select_guide(mirrored.data_node)

    def context_delete(self, item):
        """Delete the module (root guide + data node) after confirmation."""

        data = item.data(0, QtCore.Qt.UserRole)

        if not sceneU.exists(data):
            return

        confirm = QtWidgets.QMessageBox.question(
            self,
            "Delete Module",
            f"Delete '{data}' and its guides?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )

        if confirm != QtWidgets.QMessageBox.Yes:
            return

        instance = registry.load_guide(data)

        if instance:
            instance.delete()

        self.refresh_outliner()

    # ------------------------------------------------------
    # CONTEXT MENU (MULTI-SELECTION)
    # ------------------------------------------------------

    def context_select_roots_multi(self, items):
        """Select the root guides of every given tree item in the Maya scene."""

        roots = []

        for item in items:

            data = item.data(0, QtCore.Qt.UserRole)
            root = registry.get_base_guides_class().get_root_node(data)

            if root:
                roots.append(root)

        if roots:
            sceneU.select(roots)

    def context_duplicate_multi(self, items):
        """Duplicate every selected module, then refresh once."""

        duplicated_nodes = []

        for item in items:

            data = item.data(0, QtCore.Qt.UserRole)

            if not sceneU.exists(data):
                continue

            instance = registry.load_guide(data)

            if not instance:
                continue

            duplicated = instance.duplicate()

            if duplicated:
                duplicated_nodes.append(duplicated.data_node)

        self.refresh_outliner()

        if duplicated_nodes:
            self.select_guide(duplicated_nodes[-1])

    def context_mirror_multi(self, items):
        """Create a mirror of every selected Left/Right module, then refresh once."""

        side_map = {"Left": "Right", "Right": "Left"}
        mirrored_nodes = []

        for item in items:

            data = item.data(0, QtCore.Qt.UserRole)

            if not sceneU.exists(data):
                continue

            instance = registry.load_guide(data)

            if not instance:
                continue

            replace_side = side_map.get(instance.side)

            if not replace_side:
                continue

            mirrored = instance.create_mirror(replace_side=replace_side)

            if mirrored:
                mirrored_nodes.append(mirrored.data_node)

        self.refresh_outliner()

        if mirrored_nodes:
            self.select_guide(mirrored_nodes[-1])

    def context_delete_multi(self, items):
        """Delete every selected module after a single confirmation."""

        data_nodes = [item.data(0, QtCore.Qt.UserRole) for item in items]
        data_nodes = [data for data in data_nodes if sceneU.exists(data)]

        if not data_nodes:
            return

        confirm = QtWidgets.QMessageBox.question(
            self,
            "Delete Modules",
            f"Delete {len(data_nodes)} module(s) and their guides?",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )

        if confirm != QtWidgets.QMessageBox.Yes:
            return

        for data_node in data_nodes:

            instance = registry.load_guide(data_node)

            if instance:
                instance.delete()

        self.refresh_outliner()
