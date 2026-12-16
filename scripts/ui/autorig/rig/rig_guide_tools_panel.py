from PySide6 import QtWidgets, QtCore

from ....core import log
from ....core.utilities import guide_utilities as guideU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(guideU)
reload(sceneU)


SCALE_STEPS = (0.5, 0.8, 1.25, 2.0)

# ==========================================================
# GUIDE TOOLS PANEL
# ==========================================================

class GuideToolsPanel(QtWidgets.QWidget):

    """
    Tools on the guides of a rig data (combo) or of the selection:
    select every guide / root, always draw on top on / off, scale the guide shapes.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.refresh_rig_combo()
        self.update_scope_ui()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_rig_combo()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        # SCOPE
        self.scope_rig = QtWidgets.QRadioButton("Rig data")
        self.scope_selection = QtWidgets.QRadioButton("Selected guides")
        self.scope_rig.setChecked(True)
        self.scope_selection.setToolTip("Les guides sélectionnés dans Maya.")

        self.scope_group = QtWidgets.QButtonGroup(self)
        self.scope_group.addButton(self.scope_rig)
        self.scope_group.addButton(self.scope_selection)

        self.rig_combo = QtWidgets.QComboBox()
        self.rig_combo.setToolTip("Rig data dont les guides sont utilisés (All Guides = tous les modules).")

        self.scope_label = QtWidgets.QLabel("")
        self.scope_label.setStyleSheet("color: #888;")

        # SELECT
        self.select_guides_button = QtWidgets.QPushButton("Select All Guides")
        self.select_guides_button.setToolTip("Sélectionne root, guides et pivots de chaque module du rig data.")
        self.select_roots_button = QtWidgets.QPushButton("Select Roots")
        self.select_roots_button.setToolTip("Sélectionne seulement les root guides.")

        # DRAW ON TOP
        self.draw_on_top_on_button = QtWidgets.QPushButton("On")
        self.draw_on_top_off_button = QtWidgets.QPushButton("Off")

        # SCALE
        self.scale_buttons = {}

        for factor in SCALE_STEPS:
            button = QtWidgets.QPushButton(f"x{factor:g}")
            button.setMinimumWidth(0)
            button.setToolTip(f"Shapes des guides x {factor:g}")
            self.scale_buttons[factor] = button

        self.scale_field = QtWidgets.QDoubleSpinBox()
        self.scale_field.setRange(0.01, 100.0)
        self.scale_field.setDecimals(2)
        self.scale_field.setSingleStep(0.1)
        self.scale_field.setValue(1.5)

        self.scale_button = QtWidgets.QPushButton("Scale")

        self.report_label = QtWidgets.QLabel("")
        self.report_label.setWordWrap(True)

    def build_layout(self):

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        root.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)

        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # SCOPE
        scope_box, scope_layout = self._box("GUIDES SHAPES")
        scope_rig_row = QtWidgets.QHBoxLayout()
        scope_rig_row.addWidget(self.scope_rig)
        scope_rig_row.addWidget(self.rig_combo, 1)
        scope_layout.addLayout(scope_rig_row)
        scope_layout.addWidget(self.scope_selection)
        scope_layout.addWidget(self.scope_label)
        layout.addWidget(scope_box)

        # SELECT
        select_box, select_layout = self._box("SELECT")
        select_row = QtWidgets.QHBoxLayout()
        select_row.addWidget(self.select_guides_button)
        select_row.addWidget(self.select_roots_button)
        select_layout.addLayout(select_row)
        layout.addWidget(select_box)

        # DRAW ON TOP
        draw_box, draw_layout = self._box("ALWAYS DRAW ON TOP")
        draw_row = QtWidgets.QHBoxLayout()
        draw_row.addWidget(self.draw_on_top_on_button)
        draw_row.addWidget(self.draw_on_top_off_button)
        draw_layout.addLayout(draw_row)
        layout.addWidget(draw_box)

        # SCALE
        scale_box, scale_layout = self._box("SCALE GUIDE SHAPES")

        steps_row = QtWidgets.QHBoxLayout()
        steps_row.setSpacing(3)
        for factor in SCALE_STEPS:
            steps_row.addWidget(self.scale_buttons[factor])
        scale_layout.addLayout(steps_row)

        factor_row = QtWidgets.QHBoxLayout()
        factor_row.addWidget(QtWidgets.QLabel("Factor"))
        factor_row.addWidget(self.scale_field, 1)
        factor_row.addWidget(self.scale_button)
        scale_layout.addLayout(factor_row)

        hint = QtWidgets.QLabel("Seules les shapes changent : la position / l'échelle des guides est gardée.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888;")
        scale_layout.addWidget(hint)

        layout.addWidget(scale_box)

        layout.addWidget(self.report_label)
        layout.addStretch()

    @staticmethod
    def _box(text):
        box = QtWidgets.QFrame()
        box.setFrameShape(QtWidgets.QFrame.StyledPanel)

        box_layout = QtWidgets.QVBoxLayout(box)

        title = QtWidgets.QLabel(text)
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        box_layout.addWidget(title)

        return box, box_layout

    def create_connections(self):

        self.scope_rig.toggled.connect(self.update_scope_ui)
        self.scope_selection.toggled.connect(self.update_scope_ui)
        self.rig_combo.currentIndexChanged.connect(self.update_scope_ui)

        self.select_guides_button.clicked.connect(lambda: self.select(roots_only=False))
        self.select_roots_button.clicked.connect(lambda: self.select(roots_only=True))

        self.draw_on_top_on_button.clicked.connect(lambda: self.draw_on_top(True))
        self.draw_on_top_off_button.clicked.connect(lambda: self.draw_on_top(False))

        for factor, button in self.scale_buttons.items():
            button.clicked.connect(lambda checked=False, f=factor: self.scale(f))

        self.scale_button.clicked.connect(lambda: self.scale(self.scale_field.value()))

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def refresh_rig_combo(self):
        """'All Guides' + every '*_RIG_DATA', the current choice kept."""

        current = self.rig_combo.currentData()

        self.rig_combo.blockSignals(True)

        try:
            self.rig_combo.clear()
            self.rig_combo.addItem("All Guides", None)

            for rig in guideU.list_rig_data():
                self.rig_combo.addItem(rig, rig)

            index = self.rig_combo.findData(current) if current else -1
            self.rig_combo.setCurrentIndex(max(index, 0))
        finally:
            self.rig_combo.blockSignals(False)

        self.update_scope_ui()

    def set_rig_data(self, rig_data):
        """Follow the rig data chosen in the main panel (None = All Guides)."""

        index = self.rig_combo.findData(rig_data) if rig_data else 0

        if index == -1:
            self.refresh_rig_combo()
            index = self.rig_combo.findData(rig_data)

        if index != -1:
            self.rig_combo.setCurrentIndex(index)

    def update_scope_ui(self, *_):
        by_rig = self.scope_rig.isChecked()
        self.rig_combo.setEnabled(by_rig)

        if by_rig:
            self.scope_label.setText(f"{len(guideU.list_modules(self.rig_combo.currentData()))} module(s)")
        else:
            self.scope_label.setText("Guides sélectionnés au moment du clic.")

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def get_guides(self, roots_only=False):
        """Guides of the scope: every module of the rig data, or the selected guides."""

        if self.scope_selection.isChecked():
            guides = guideU.selected_guides()

            if not guides:
                log.warning("Sélectionne des guides.")

            return guides

        guides = []

        for data_node in guideU.list_modules(self.rig_combo.currentData()):
            guides.extend(guide for guide in guideU.module_guides(data_node, roots_only) if guide not in guides)

        if not guides:
            log.warning("Aucun guide trouvé pour ce rig data.")

        return guides

    def run(self, label, action):
        return sceneU.run_undo(label, action)

    def select(self, roots_only=False):
        """
        Select every guide (or only the roots) of the rig data; in 'Selected guides' mode,
        of the modules of the selected guides.
        """

        if self.scope_selection.isChecked():
            guides = []

            for data_node in guideU.guide_modules(guideU.selected_guides()):
                guides.extend(guide for guide in guideU.module_guides(data_node, roots_only) if guide not in guides)

            if not guides:
                log.warning("Sélectionne des guides.")
        else:
            guides = self.get_guides(roots_only=roots_only)

        if guides:
            sceneU.select(guides)
            self.report_label.setText(f"{len(guides)} guide(s) sélectionné(s).")

    def draw_on_top(self, state):
        """Always draw on top on / off for the guide shapes."""

        guides = self.get_guides()

        if not guides:
            return

        count = self.run("Guides Draw On Top", lambda: guideU.set_draw_on_top(guides, state))

        if count is not None:
            self.report_label.setText(f"Always draw on top {'on' if state else 'off'} : {count} shape(s).")

    def scale(self, factor):
        """Scale the guide shapes, the selection kept."""

        guides = self.get_guides()

        if not guides:
            return

        count = sceneU.run_undo("Scale Guide Shapes", guideU.scale_guide_shapes, guides, factor, keep_selection=True)

        if count is not None:
            self.report_label.setText(f"Shapes x{factor:g} sur {count} guide(s).")
