from PySide6 import QtWidgets, QtCore


# ==========================================================
# SHAPES COMMON (widgets shared by the Shapes panels)
# ==========================================================
#
#   UI only. The scene commands of the Shapes tab are in core/utilities/shape_utilities.py.
#


def title(text):
    """Bold centered panel title."""

    label = QtWidgets.QLabel(text)
    label.setAlignment(QtCore.Qt.AlignCenter)
    label.setStyleSheet("font-weight: bold;")
    return label


def separator():
    """Horizontal line."""

    line = QtWidgets.QFrame()
    line.setFrameShape(QtWidgets.QFrame.HLine)
    line.setFrameShadow(QtWidgets.QFrame.Sunken)
    return line


AXIS_COLORS = {"X": "#e05555", "Y": "#5cc25c", "Z": "#5a8ee6"}


def section(text):
    """Small section header: grey uppercase label followed by a line."""

    label = QtWidgets.QLabel(text.upper())
    label.setStyleSheet("color: #9a9a9a; font-size: 10px; font-weight: bold; letter-spacing: 1px;")

    line = QtWidgets.QFrame()
    line.setFrameShape(QtWidgets.QFrame.HLine)
    line.setStyleSheet("color: #444;")

    widget = QtWidgets.QWidget()
    layout = QtWidgets.QHBoxLayout(widget)
    layout.setContentsMargins(0, 6, 0, 0)
    layout.setSpacing(6)
    layout.addWidget(label)
    layout.addWidget(line, 1)

    return widget


def axis_label(axis):
    """Bold 'X' / 'Y' / 'Z' label in the axis color."""

    label = QtWidgets.QLabel(axis)
    label.setFixedWidth(14)
    label.setAlignment(QtCore.Qt.AlignCenter)
    label.setStyleSheet(f"color: {AXIS_COLORS.get(axis, '#ccc')}; font-weight: bold;")
    return label


def small_button(text, tooltip=None):
    """Compact button that shares the row width with its neighbours."""

    button = QtWidgets.QPushButton(text)
    button.setMinimumWidth(0)
    button.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
    button.setStyleSheet("QPushButton { padding: 3px 0px; min-width: 0px; }")

    if tooltip:
        button.setToolTip(tooltip)

    return button


def button_grid(rows, spacing=3):
    """QGridLayout from rows of widgets (None = empty cell)."""

    grid = QtWidgets.QGridLayout()
    grid.setHorizontalSpacing(spacing)
    grid.setVerticalSpacing(spacing)

    for row, widgets in enumerate(rows):
        for column, widget in enumerate(widgets):
            if widget is not None:
                grid.addWidget(widget, row, column)

    return grid


class Panel(QtWidgets.QFrame):

    """
    Framed panel with a bold title: subclasses fill self.content (QVBoxLayout).
    add_header_widget() puts a widget on the right of the title (title then left aligned).
    """

    def __init__(self, text, parent=None):
        super().__init__(parent)

        self.setFrameShape(QtWidgets.QFrame.StyledPanel)

        self.title_label = title(text)

        self.header = QtWidgets.QHBoxLayout()
        self.header.addWidget(self.title_label, 1)

        self.content = QtWidgets.QVBoxLayout(self)
        self.content.setSpacing(6)
        self.content.addLayout(self.header)

    def add_header_widget(self, widget):
        """Widget on the right of the title (like the blendshape mesh list header)."""

        self.title_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        self.header.addWidget(widget)
        return widget
