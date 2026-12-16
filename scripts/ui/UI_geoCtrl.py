from PySide6 import QtWidgets, QtCore, QtGui
import maya.cmds as cmds
import maya.OpenMayaUI as omui
from shiboken6 import wrapInstance

from tools import geoCtrl
from tools.utilities import geo_utilities

from importlib import reload
reload(geoCtrl)
reload(geo_utilities)

def get_maya_main_window():
    main_window_ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(main_window_ptr), QtWidgets.QWidget)

class CollapsiblePanel(QtWidgets.QFrame):
    def __init__(self, title="Panel"):
        super().__init__()

        self.setMaximumWidth(0)
        self.setMinimumWidth(0)

        self.content = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.content)

        self.anim = QtCore.QPropertyAnimation(self, b"maximumWidth")
        self.anim.setDuration(250)
        self.anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)

        self.expanded = False
        self.target_width = 200

    def toggle(self):
        self.anim.stop()
        if self.expanded:
            self.anim.setStartValue(self.width())
            self.anim.setEndValue(0)
        else:
            self.anim.setStartValue(self.width())
            self.anim.setEndValue(self.target_width)

        self.expanded = not self.expanded
        self.anim.start()


class CtrlGeoUI(QtWidgets.QWidget):
    def __init__(self, parent=get_maya_main_window()):
        super().__init__(parent)

        self.setWindowTitle("CtrlGeo")
        self.setObjectName("CtrlGeoUI")
        self.setMinimumWidth(520)
        self.setWindowFlags(QtCore.Qt.Window)

        self.selected_color = QtGui.QColor(200, 200, 200)
        self.setStyleSheet(self.get_stylesheet())

        # ===== MAIN LAYOUT =====
        main_layout = QtWidgets.QHBoxLayout(self)

        # ===== LEFT SIDE =====
        left_container = QtWidgets.QVBoxLayout()

        # --- TOP BAR (buttons à droite) ---
        buttonPanel_container = QtWidgets.QVBoxLayout()
        
        self.tab1_btn = QtWidgets.QPushButton("▶")
        self.tab2_btn = QtWidgets.QPushButton("▶")
        
        # taille carrée
        self.tab1_btn.setFixedSize(32, 32)
        self.tab2_btn.setFixedSize(32, 32)
        
        # style flat
        button_style = """
        QPushButton {
            background-color: #444;
            border: none;
            border-radius: 0px;
            font-size: 14px;
        }
        
        QPushButton:hover {
            background-color: #555;
        }
        
        QPushButton:pressed {
            background-color: #666;
        }
        """
        
        self.tab1_btn.setStyleSheet(button_style)
        self.tab2_btn.setStyleSheet(button_style)
        
        buttonPanel_container.addWidget(self.tab1_btn)
        buttonPanel_container.addWidget(self.tab2_btn)
        buttonPanel_container.addStretch()

        # --- MAIN CONTENT ---
        content_widget = QtWidgets.QWidget()
        content_layout = QtWidgets.QVBoxLayout(content_widget)

        # NAME
        name_layout = QtWidgets.QHBoxLayout()
        self.name_input = QtWidgets.QLineEdit()
        name_layout.addWidget(QtWidgets.QLabel("Name:"))
        name_layout.addWidget(self.name_input)
        content_layout.addLayout(name_layout)

        content_layout.addWidget(self.separator())

        # FACES
        face_layout = QtWidgets.QHBoxLayout()

        self.face_input = QtWidgets.QLineEdit()
        self.face_input.setReadOnly(True)

        self.face_btn = QtWidgets.QPushButton("Get")
        self.face_btn.clicked.connect(self.get_faces)

        self.face_select_btn = QtWidgets.QPushButton("Select")
        self.face_select_btn.clicked.connect(self.select_faces)

        face_layout.addWidget(QtWidgets.QLabel("Faces:"))
        face_layout.addWidget(self.face_input)
        face_layout.addWidget(self.face_btn)
        face_layout.addWidget(self.face_select_btn)

        content_layout.addLayout(face_layout)


        # VERTEX
        vert_layout = QtWidgets.QHBoxLayout()

        self.vert_input = QtWidgets.QLineEdit()
        self.vert_input.setReadOnly(True)

        self.vert_btn = QtWidgets.QPushButton("Get")
        self.vert_btn.clicked.connect(self.get_vertex)

        self.vert_select_btn = QtWidgets.QPushButton("Select")
        self.vert_select_btn.clicked.connect(self.select_vertex)

        vert_layout.addWidget(QtWidgets.QLabel("Vertex:"))
        vert_layout.addWidget(self.vert_input)
        vert_layout.addWidget(self.vert_btn)
        vert_layout.addWidget(self.vert_select_btn)

        content_layout.addLayout(vert_layout)

        # COLOR
        color_layout = QtWidgets.QHBoxLayout()
        self.color_btn = QtWidgets.QPushButton("Pick Color")
        self.color_btn.clicked.connect(self.pick_color)

        self.color_preview = QtWidgets.QLabel()
        self.color_preview.setFixedSize(40, 20)
        self.update_color_preview()

        self.lambert_checkbox = QtWidgets.QCheckBox("Create New Lambert")
        self.lambert_checkbox.setChecked(True)
        
        color_layout.addWidget(self.lambert_checkbox)
        
        color_layout.addWidget(self.color_btn)
        color_layout.addWidget(self.color_preview)
        content_layout.addLayout(color_layout)

        content_layout.addWidget(self.separator())


        # APPLY
        self.apply_btn = QtWidgets.QPushButton("Apply")
        self.apply_btn.setMinimumHeight(40)
        self.apply_btn.clicked.connect(self.apply_action)
        content_layout.addWidget(self.apply_btn)

        content_layout.addStretch()

        left_container.addWidget(content_widget)

        # ===== RIGHT PANELS =====
        self.panel1 = CollapsiblePanel()
        self.panel2 = CollapsiblePanel()

        # contenu panel 1
        p1_layout = QtWidgets.QVBoxLayout(self.panel1.content)
        p1_layout.addWidget(QtWidgets.QLabel("Extra Tools 1"))
        p1_layout.addWidget(QtWidgets.QPushButton("Tool A"))
        p1_layout.addWidget(QtWidgets.QPushButton("Tool B"))
        p1_layout.addStretch()

        # contenu panel 2
        p2_layout = QtWidgets.QVBoxLayout(self.panel2.content)
        p2_layout.addWidget(QtWidgets.QLabel("Extra Tools 2"))
        p2_layout.addWidget(QtWidgets.QPushButton("Tool C"))
        p2_layout.addWidget(QtWidgets.QPushButton("Tool D"))
        p2_layout.addStretch()

        # connections
        self.tab1_btn.clicked.connect(self.panel1.toggle)
        self.tab2_btn.clicked.connect(self.panel2.toggle)

        # ===== ADD TO MAIN =====
        main_layout.addLayout(left_container)
        main_layout.addLayout(buttonPanel_container)
        main_layout.addWidget(self.panel1)
        main_layout.addWidget(self.panel2)

    # -------- UI HELPERS --------
    def separator(self):
        line = QtWidgets.QFrame()
        line.setFrameShape(QtWidgets.QFrame.HLine)
        line.setFrameShadow(QtWidgets.QFrame.Sunken)
        return line

    def get_stylesheet(self):
        return """
        QWidget {
            background-color: #2b2b2b;
            color: #dddddd;
        }
        QPushButton {
            background-color: #444;
            border: 1px solid #666;
            padding: 6px;
            border-radius: 5px;
        }
        QPushButton:hover {
            background-color: #555;
        }
        QLineEdit {
            background-color: #3c3c3c;
            border: 1px solid #555;
            padding: 4px;
        }
        """

    # -------- FUNCTIONS --------
    def update_color_preview(self):
        self.color_preview.setStyleSheet(
            f"background-color: {self.selected_color.name()}; border: 1px solid #222;"
        )

    def pick_color(self):
        color = QtWidgets.QColorDialog.getColor(self.selected_color, self)
        if color.isValid():
            self.selected_color = color
            self.update_color_preview()

    def get_faces(self):
        selection = cmds.ls(sl=True)
        geo_utilities.check_face_selection(selection)
        self.face_input.setText(", ".join(selection))

    def get_vertex(self):
        selection = cmds.ls(sl=True)
        geo_utilities.check_single_vertex_selection(selection)
        self.vert_input.setText(", ".join(selection))

    def select_faces(self):
        faces = self.face_input.text()
        if not faces:
            return
        cmds.select(faces.split(", "), r=True)


    def select_vertex(self):
        verts = self.vert_input.text()
        if not verts:
            return
        cmds.select(verts.split(", "), r=True)

    def apply_action(self):
        name = self.name_input.text()
        faces = self.face_input.text().split(", ") if self.face_input.text() else []
        vertex = self.vert_input.text().split(", ") if self.vert_input.text() else []
        print(name, faces, vertex)
        geoCtrl.createGeoCtrl(name, faces, vertex)


def show_ui():
    global ctrlgeo_ui
    try:
        ctrlgeo_ui.close()
        ctrlgeo_ui.deleteLater()
    except:
        pass

    ctrlgeo_ui = CtrlGeoUI()
    ctrlgeo_ui.show()

show_ui()