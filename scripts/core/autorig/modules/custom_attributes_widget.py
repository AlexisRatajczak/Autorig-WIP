# ====================================================================================================================
# CUSTOM ATTRIBUTES WIDGET
# ====================================================================================================================
#
#   Guide settings widget of the 'customAttributes' setting (schema widget "custom_attributes"): the user attributes
#   created by the build on the module attributes ctrl. Value: the stored JSON string (custom_attributes.dump).
#   Exposed by settings_widgets (settings_widgets.CustomAttributesWidget).
#
#       CustomAttributesWidget  separator label + table, one row per attribute:
#                               Name | Nice Name | Type | Default | Min | Max | Enum | Key
#                               Default editor per type: number / text field, checkbox (bool), entries combo (enum),
#                               X Y Z fields (vector), color picker (color); 'separator' rows (+ Separator): a new
#                               channel box separator, label = Nice Name (else Name in capitals)
#       EnumEntriesDialog       enum entries edited one by one (add, rename, remove, reorder)
#       VectorEdit              3 float fields
#       ColorButton             color swatch, QColorDialog on click (0..1 RGB)
#
# ====================================================================================================================

from importlib import reload

from PySide6 import QtWidgets, QtCore, QtGui

from . import custom_attributes

reload(custom_attributes)


TYPE_TOOLTIPS = {
    "float": "Nombre décimal",
    "int": "Nombre entier",
    "bool": "On / Off",
    "enum": "Liste d'entrées (bouton de la colonne Enum)",
    "angle": "Angle en degrés",
    "distance": "Distance (unité de la scène)",
    "vector": "3 valeurs X Y Z",
    "color": "Couleur RGB (0..1)",
    "string": "Texte (non keyable, absent de la channel box)",
    "separator": "Nouveau séparateur dans la channel box (label : Nice Name, sinon Name en majuscules)",
}

# Separator rows: bold, tinted (visible sections in the list).
SEPARATOR_ROW_COLOR = QtGui.QColor(80, 80, 95)


# ==========================================================
# SMALL EDITORS
# ==========================================================

class VectorEdit(QtWidgets.QWidget):

    """3 float fields (X Y Z). 'changed' when a field is committed with a new value."""

    changed = QtCore.Signal()

    def __init__(self, value=(0.0, 0.0, 0.0), parent=None):
        super().__init__(parent)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(2, 0, 2, 0)
        layout.setSpacing(2)

        self.spins = []

        for axis, component in zip("XYZ", value):

            spin = QtWidgets.QDoubleSpinBox()
            spin.setRange(-1e6, 1e6)
            spin.setDecimals(3)
            spin.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
            spin.setToolTip(axis)
            spin.setMinimumWidth(42)
            spin.setValue(float(component))
            spin.editingFinished.connect(self._on_finished)

            layout.addWidget(spin)
            self.spins.append(spin)

        self._last = self.value()

    def value(self):
        return [spin.value() for spin in self.spins]

    def _on_finished(self):
        if self.value() != self._last:
            self._last = self.value()
            self.changed.emit()


class ColorButton(QtWidgets.QPushButton):

    """Color swatch (RGB 0..1); click: QColorDialog. 'changed' when a new color is picked."""

    changed = QtCore.Signal()

    def __init__(self, value=(1.0, 1.0, 1.0), parent=None):
        super().__init__(parent)

        self._value = [float(component) for component in value]
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.clicked.connect(self.pick)
        self._update()

    def value(self):
        return list(self._value)

    def pick(self):

        color = QtWidgets.QColorDialog.getColor(
            QtGui.QColor.fromRgbF(*[min(max(c, 0.0), 1.0) for c in self._value]), self, "Couleur par défaut"
        )

        if not color.isValid():
            return

        value = [round(color.redF(), 4), round(color.greenF(), 4), round(color.blueF(), 4)]

        if value != self._value:
            self._value = value
            self._update()
            self.changed.emit()

    def _update(self):

        r, g, b = (int(min(max(c, 0.0), 1.0) * 255) for c in self._value)

        self.setStyleSheet(f"QPushButton {{ background-color: rgb({r}, {g}, {b}); border: 1px solid #222; }}")
        self.setToolTip("RGB : " + ", ".join(f"{c:g}" for c in self._value))


class EnumEntriesDialog(QtWidgets.QDialog):

    """
    Enum entries edited one by one: each entry is its own line (double-click / F2 to rename),
    + Add, - Remove, up / down. entries(): the sanitized list (custom_attributes.sanitize_enum).
    """

    def __init__(self, entries, attribute="", parent=None):
        super().__init__(parent)

        self.setWindowTitle(f"Enum : {attribute}" if attribute else "Enum")
        self.setMinimumWidth(260)

        layout = QtWidgets.QVBoxLayout(self)

        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.setEditTriggers(
            QtWidgets.QAbstractItemView.DoubleClicked | QtWidgets.QAbstractItemView.EditKeyPressed
        )

        for entry in entries:
            self._add_item(entry)

        layout.addWidget(self.list_widget)

        buttons = QtWidgets.QHBoxLayout()

        add_button = QtWidgets.QPushButton("+ Add")
        remove_button = QtWidgets.QPushButton("- Remove")
        up_button = QtWidgets.QPushButton("▲")
        down_button = QtWidgets.QPushButton("▼")

        for button in (up_button, down_button):
            button.setFixedWidth(32)

        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)
        buttons.addStretch()
        buttons.addWidget(up_button)
        buttons.addWidget(down_button)

        layout.addLayout(buttons)

        box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        layout.addWidget(box)

        add_button.clicked.connect(self.add_entry)
        remove_button.clicked.connect(self.remove_entry)
        up_button.clicked.connect(lambda: self.move_entry(-1))
        down_button.clicked.connect(lambda: self.move_entry(1))
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)

    def _add_item(self, text, row=None):

        item = QtWidgets.QListWidgetItem(text)
        item.setFlags(item.flags() | QtCore.Qt.ItemIsEditable)

        if row is None:
            self.list_widget.addItem(item)
        else:
            self.list_widget.insertItem(row, item)

        return item

    def add_entry(self):
        """New entry after the current one, in edit mode."""

        existing = self.entries()
        name, index = "Entry", 1

        while name in existing:
            index += 1
            name = f"Entry{index}"

        row = self.list_widget.currentRow()
        item = self._add_item(name, row + 1 if row >= 0 else None)

        self.list_widget.setCurrentItem(item)
        self.list_widget.editItem(item)

    def remove_entry(self):

        row = self.list_widget.currentRow()

        if row >= 0:
            self.list_widget.takeItem(row)

    def move_entry(self, step):

        row = self.list_widget.currentRow()
        target = row + step

        if row < 0 or not 0 <= target < self.list_widget.count():
            return

        item = self.list_widget.takeItem(row)
        self.list_widget.insertItem(target, item)
        self.list_widget.setCurrentRow(target)

    def entries(self):
        return custom_attributes.sanitize_enum(
            [self.list_widget.item(row).text() for row in range(self.list_widget.count())]
        )

    def accept(self):

        if not self.entries():
            QtWidgets.QMessageBox.warning(self, "Enum", "Il faut au moins une entrée.")
            return

        super().accept()


# ==========================================================
# CUSTOM ATTRIBUTES WIDGET
# ==========================================================

class CustomAttributesWidget(QtWidgets.QWidget):

    """
    User defined attributes of a module (setting 'customAttributes'), created by the build on the module
    attributes ctrl, after a channel box separator. One row per attribute:

        Name | Nice Name | Type | Default | Min | Max | Enum | Key

    The Default cell follows the type (see the module header); Min / Max only for float / int / angle /
    distance, Enum (button: entries edited one by one) only for enum, greyed otherwise. A type change resets
    the default to the new type's. Names are made valid and unique, defaults clamped in min / max. Value: the
    stored JSON string (custom_attributes.dump), emitted by 'changed' after each committed edit.
    """

    changed = QtCore.Signal(object)

    COLUMNS = ("Name", "Nice Name", "Type", "Default", "Min", "Max", "Enum", "Key")
    NAME, NICE, TYPE, DEFAULT, MIN, MAX, ENUM, KEY = range(len(COLUMNS))

    ROW_HEIGHT = 26
    VISIBLE_ROWS = 5

    def __init__(self, value=None, parent=None):
        super().__init__(parent)

        self._loading = False
        self._last_value = None
        self._edit_pending = False

        # Displayed entries (normalized) and the default value reader of each row.
        self._rows = []
        self._default_readers = []

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Separator label
        separator_layout = QtWidgets.QHBoxLayout()
        separator_layout.addWidget(QtWidgets.QLabel("Separator"))

        self.separator_edit = QtWidgets.QLineEdit()
        self.separator_edit.setPlaceholderText("aucun séparateur")
        self.separator_edit.setToolTip("Label du séparateur dans la channel box, avant les attributs (vide = aucun).")
        separator_layout.addWidget(self.separator_edit)

        layout.addLayout(separator_layout)

        # Table
        self.table = QtWidgets.QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(self.ROW_HEIGHT)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(
            QtWidgets.QAbstractItemView.DoubleClicked
            | QtWidgets.QAbstractItemView.EditKeyPressed
            | QtWidgets.QAbstractItemView.AnyKeyPressed
        )
        self.table.setMinimumHeight(self.ROW_HEIGHT * (self.VISIBLE_ROWS + 1) + 6)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(self.NAME, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(self.NICE, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(self.DEFAULT, QtWidgets.QHeaderView.Interactive)
        header.resizeSection(self.DEFAULT, 150)

        header_tooltips = {
            self.DEFAULT: "Valeur par défaut, éditeur selon le type",
            self.MIN: "Minimum (vide = aucun) : float, int, angle, distance",
            self.MAX: "Maximum (vide = aucun) : float, int, angle, distance",
            self.ENUM: "Entrées de l'enum (cliquer pour les éditer une par une)",
            self.KEY: "Keyable (sinon affiché dans la channel box, non keyable)",
        }

        for column, tooltip in header_tooltips.items():
            self.table.horizontalHeaderItem(column).setToolTip(tooltip)

        layout.addWidget(self.table)

        # Buttons
        buttons_layout = QtWidgets.QHBoxLayout()

        self.add_button = QtWidgets.QPushButton("+ Add")
        self.add_separator_button = QtWidgets.QPushButton("+ Separator")
        self.remove_button = QtWidgets.QPushButton("- Remove")
        self.up_button = QtWidgets.QPushButton("▲")
        self.down_button = QtWidgets.QPushButton("▼")

        self.add_button.setToolTip("Ajouter un attribut")
        self.add_separator_button.setToolTip("Ajouter un séparateur : les attributs suivants sont rangés dessous")
        self.remove_button.setToolTip("Supprimer les attributs sélectionnés")
        self.up_button.setToolTip("Monter (ordre dans la channel box)")
        self.down_button.setToolTip("Descendre (ordre dans la channel box)")

        for button in (self.up_button, self.down_button):
            button.setFixedWidth(32)

        buttons_layout.addWidget(self.add_button)
        buttons_layout.addWidget(self.add_separator_button)
        buttons_layout.addWidget(self.remove_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.up_button)
        buttons_layout.addWidget(self.down_button)

        layout.addLayout(buttons_layout)

        self.set_value(value)

        self.table.itemChanged.connect(self._on_edited)
        self.separator_edit.editingFinished.connect(self._on_edited)
        self.add_button.clicked.connect(self.add_attribute)
        self.add_separator_button.clicked.connect(self.add_separator)
        self.remove_button.clicked.connect(self.remove_selected)
        self.up_button.clicked.connect(lambda: self.move_selected(-1))
        self.down_button.clicked.connect(lambda: self.move_selected(1))

    # --------------------------------------------------
    # VALUE
    # --------------------------------------------------

    def set_value(self, value):
        """Fill the widget from the stored value (JSON string / dict / list). Nothing emitted."""

        data = custom_attributes.parse(value)
        stored = custom_attributes.dump(data["separator"], data["attributes"])

        # Same content already shown (ex: refresh after our own edit): keep the table (selection, scroll).
        if stored == self._last_value:
            return

        self._last_value = stored
        self._fill(data["separator"], data["attributes"])

    def get_value(self):
        """Stored JSON string of the separator + rows (normalized)."""

        return custom_attributes.dump(self.separator_edit.text(), self.get_entries())

    def get_entries(self):

        """
        Entry of every row, read from the table. A row whose type was just changed gets the default
        value (and enum entries) of its new type.
        """

        entries = []

        for row in range(self.table.rowCount()):

            shown = self._rows[row] if row < len(self._rows) else custom_attributes.default_entry()

            combo = self.table.cellWidget(row, self.TYPE)
            kind = combo.currentText() if combo else shown["type"]

            key_item = self.table.item(row, self.KEY)

            entry = {
                "name": self._text(row, self.NAME),
                "niceName": self._text(row, self.NICE),
                "type": kind,
                "min": self._text(row, self.MIN),
                "max": self._text(row, self.MAX),
                "enum": list(shown["enum"]),
                "keyable": key_item is None or key_item.checkState() == QtCore.Qt.Checked,
            }

            if kind != shown["type"]:
                entry["default"] = custom_attributes.default_value(kind)

                if kind not in custom_attributes.NUMERIC_TYPES or shown["type"] not in custom_attributes.NUMERIC_TYPES:
                    entry["min"] = entry["max"] = None

                if kind == "enum" and not entry["enum"]:
                    entry["enum"] = list(custom_attributes.DEFAULT_ENUM)

                if kind in custom_attributes.NON_KEYABLE_TYPES:
                    entry["keyable"] = False
                elif shown["type"] in custom_attributes.NON_KEYABLE_TYPES:
                    entry["keyable"] = True

                # Separator: its label comes from the name when it has none; back to an attribute,
                # that automatic label is dropped (Nice Name auto again).
                if kind == custom_attributes.SEPARATOR_TYPE and not entry["niceName"]:
                    entry["niceName"] = custom_attributes.separator_label(entry)

                elif shown["type"] == custom_attributes.SEPARATOR_TYPE and \
                        entry["niceName"].upper() == custom_attributes.separator_label(entry, nice=False):
                    entry["niceName"] = ""

            else:
                reader = self._default_readers[row] if row < len(self._default_readers) else None
                entry["default"] = reader() if reader else shown["default"]

            entries.append(entry)

        return entries

    # --------------------------------------------------
    # EDIT
    # --------------------------------------------------

    def add_attribute(self):
        """Add a float attribute with a free name, after the current row (else at the end), and select it."""

        self._insert(lambda name: custom_attributes.default_entry(name), "customAttr")

    def add_separator(self):
        """Add a separator (free name, label 'SECTION'), after the current row (else at the end), and select it."""

        self._insert(lambda name: custom_attributes.default_separator(name, "SECTION"), "sepSection")

    def _insert(self, make_entry, base_name):

        """Insert make_entry(free name from 'base_name') after the current row (else at the end) and select it."""

        data = custom_attributes.parse(self.get_value())
        entries = data["attributes"]

        used = {entry["name"] for entry in entries}
        name, index = base_name, 1

        while name in used:
            name = f"{base_name}{index}"
            index += 1

        rows = self._selected_rows()
        position = rows[-1] + 1 if rows else len(entries)

        entries.insert(position, make_entry(name))

        self._commit(data["separator"], entries, select=position)

    def remove_selected(self):
        """Remove the selected rows."""

        rows = self._selected_rows()

        if not rows:
            return

        data = custom_attributes.parse(self.get_value())
        entries = [entry for row, entry in enumerate(data["attributes"]) if row not in rows]

        self._commit(data["separator"], entries, select=min(rows[0], len(entries) - 1))

    def move_selected(self, step):
        """Move the current row up (-1) / down (+1): channel box order."""

        rows = self._selected_rows()

        if len(rows) != 1:
            return

        data = custom_attributes.parse(self.get_value())
        entries = data["attributes"]

        row = rows[0]
        target = row + step

        if row >= len(entries) or not 0 <= target < len(entries):
            return

        entries[row], entries[target] = entries[target], entries[row]

        self._commit(data["separator"], entries, select=target)

    def edit_enum(self, row):

        """Enum entries of 'row' edited one by one (EnumEntriesDialog); the default entry is kept by name."""

        entries = self.get_entries()

        if not 0 <= row < len(entries):
            return

        entry = custom_attributes.normalize_entry(entries[row])

        if not entry:
            return

        dialog = EnumEntriesDialog(entry["enum"], attribute=entry["name"], parent=self)

        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return

        default_name = entry["enum"][entry["default"]] if entry["enum"] else None

        entries[row]["enum"] = dialog.entries()
        entries[row]["default"] = default_name if default_name in entries[row]["enum"] else 0

        self._commit(self.separator_edit.text(), entries, select=row)

    def _on_edited(self, *args):
        """A cell / editor / the separator was committed: processed once, after the signal."""

        if self._loading or self._edit_pending:
            return

        # Never rebuild inside the emitting widget's own signal (table itemChanged, cell combos).
        self._edit_pending = True
        QtCore.QTimer.singleShot(0, self._process_edit)

    def _process_edit(self):

        """Emit the normalized value; rebuild the table only when the display must change (new type, cleaned name...)."""

        self._edit_pending = False

        entries = self.get_entries()
        data = custom_attributes.parse(custom_attributes.dump(self.separator_edit.text(), entries))

        if self._needs_refill(data["separator"], data["attributes"]):
            self._commit(data["separator"], data["attributes"], select=self._current_row())
            return

        self._rows = data["attributes"]
        self._emit(custom_attributes.dump(data["separator"], data["attributes"]))

    def _needs_refill(self, separator, entries):

        """True when the table does not show 'entries' as they are (row count, type, cleaned name, numbers)."""

        if separator != self.separator_edit.text() or len(entries) != self.table.rowCount():
            return True

        for row, entry in enumerate(entries):

            combo = self.table.cellWidget(row, self.TYPE)
            shown_type = self._rows[row]["type"] if row < len(self._rows) else None

            if combo is None or combo.currentText() != shown_type or entry["type"] != shown_type:
                return True

            if self._text(row, self.NAME) != entry["name"] or self._text(row, self.NICE) != entry["niceName"]:
                return True

            if entry["type"] in custom_attributes.NUMERIC_TYPES:
                for column, key in ((self.DEFAULT, "default"), (self.MIN, "min"), (self.MAX, "max")):
                    if self._text(row, column) != self._format(entry[key]):
                        return True

            if entry["type"] == "string":
                item = self.table.item(row, self.DEFAULT)
                if item is None or item.text() != entry["default"]:
                    return True

        return False

    def _commit(self, separator, entries, select=None):
        """Show 'entries', select row 'select', emit the value if it changed."""

        value = custom_attributes.dump(separator, entries)
        data = custom_attributes.parse(value)

        self._fill(data["separator"], data["attributes"])

        if select is not None and 0 <= select < self.table.rowCount():
            self.table.selectRow(select)

        self._emit(value)

    def _emit(self, value):

        if value != self._last_value:
            self._last_value = value
            self.changed.emit(value)

    # --------------------------------------------------
    # TABLE
    # --------------------------------------------------

    def _fill(self, separator, entries):

        self._loading = True

        try:
            self.separator_edit.setText(separator)

            self._rows = [dict(entry) for entry in entries]
            self._default_readers = []

            self.table.setRowCount(0)
            self.table.setRowCount(len(entries))

            for row, entry in enumerate(entries):
                self._default_readers.append(self._fill_row(row, entry))
        finally:
            self._loading = False

    def _fill_row(self, row, entry):

        """Fill the cells of one row. Returns the reader of its default value."""

        kind = entry["type"]
        numeric = kind in custom_attributes.NUMERIC_TYPES
        disabled_brush = self.palette().brush(QtGui.QPalette.Disabled, QtGui.QPalette.Text)

        def text_item(text, editable=True, tooltip=None):

            item = QtWidgets.QTableWidgetItem(text)

            if tooltip:
                item.setToolTip(tooltip)

            if not editable:
                item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
                item.setForeground(disabled_brush)

            return item

        unused = f"Inutilisé pour le type {kind}."
        separator = kind == custom_attributes.SEPARATOR_TYPE

        self.table.setItem(row, self.NAME, text_item(entry["name"], tooltip="Nom de l'attribut (lettres, chiffres, _)"))
        self.table.setItem(row, self.NICE, text_item(
            entry["niceName"],
            tooltip="Label du séparateur (vide = Name en majuscules)" if separator else "Nom affiché (vide = auto)",
        ))

        # Min / Max
        unit = " (degrés)" if kind == "angle" else ""

        self.table.setItem(row, self.MIN, text_item(
            self._format(entry["min"]) if numeric else "", editable=numeric,
            tooltip=f"Minimum{unit}, vide = aucun" if numeric else unused,
        ))
        self.table.setItem(row, self.MAX, text_item(
            self._format(entry["max"]) if numeric else "", editable=numeric,
            tooltip=f"Maximum{unit}, vide = aucun" if numeric else unused,
        ))

        # Type
        combo = QtWidgets.QComboBox()

        for index, name in enumerate(custom_attributes.TYPES):
            combo.addItem(name)
            combo.setItemData(index, TYPE_TOOLTIPS.get(name, name), QtCore.Qt.ToolTipRole)

        combo.setCurrentText(kind)
        combo.currentIndexChanged.connect(self._on_edited)
        self.table.setCellWidget(row, self.TYPE, combo)

        # Enum entries
        if kind == "enum":
            button = QtWidgets.QPushButton(", ".join(entry["enum"]))
            button.setToolTip("Entrées : " + ", ".join(entry["enum"]) + "\nCliquer pour les éditer une par une.")
            button.clicked.connect(lambda checked=False, r=row: self.edit_enum(r))
            self.table.setItem(row, self.ENUM, text_item("", editable=False))
            self.table.setCellWidget(row, self.ENUM, button)
        else:
            self.table.setItem(row, self.ENUM, text_item("", editable=False, tooltip=unused))

        # Keyable (string / separator: never keyable)
        key_item = QtWidgets.QTableWidgetItem()

        if kind in custom_attributes.NON_KEYABLE_TYPES:
            key_item.setFlags(key_item.flags() & ~QtCore.Qt.ItemIsEditable & ~QtCore.Qt.ItemIsUserCheckable)
            key_item.setToolTip(f"Un {kind} n'est jamais keyable.")
        else:
            key_item.setFlags((key_item.flags() | QtCore.Qt.ItemIsUserCheckable) & ~QtCore.Qt.ItemIsEditable)
            key_item.setCheckState(QtCore.Qt.Checked if entry["keyable"] else QtCore.Qt.Unchecked)
            key_item.setToolTip("Keyable (sinon affiché dans la channel box, non keyable).")

        self.table.setItem(row, self.KEY, key_item)

        reader = self._fill_default(row, entry)

        if separator:
            self._style_separator_row(row)

        return reader

    def _style_separator_row(self, row):
        """Separator row: bold, tinted background (sections visible in the list)."""

        for column in range(self.table.columnCount()):

            item = self.table.item(row, column)

            if item is None:
                continue

            item.setBackground(SEPARATOR_ROW_COLOR)

            if column in (self.NAME, self.NICE):
                font = item.font()
                font.setBold(True)
                item.setFont(font)

    def _fill_default(self, row, entry):

        """Default value editor of the row type. Returns its reader."""

        kind = entry["type"]
        default = entry["default"]

        if kind == custom_attributes.SEPARATOR_TYPE:
            item = QtWidgets.QTableWidgetItem("")
            item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
            item.setToolTip("Un séparateur n'a pas de valeur.")
            self.table.setItem(row, self.DEFAULT, item)

            return lambda: None

        if kind in custom_attributes.NUMERIC_TYPES or kind == "string":

            tooltip = {
                "angle": "Valeur par défaut en degrés",
                "string": "Texte par défaut",
            }.get(kind, "Valeur par défaut")

            item = QtWidgets.QTableWidgetItem(default if kind == "string" else self._format(default))
            item.setToolTip(tooltip)
            self.table.setItem(row, self.DEFAULT, item)

            if kind == "string":
                return lambda: item.text()

            return lambda: item.text().strip()

        # Cell widget editors: an inert item under them.
        placeholder = QtWidgets.QTableWidgetItem()
        placeholder.setFlags(placeholder.flags() & ~QtCore.Qt.ItemIsEditable)
        self.table.setItem(row, self.DEFAULT, placeholder)

        if kind == "bool":
            check = QtWidgets.QCheckBox()
            check.setChecked(bool(default))
            check.setToolTip("Valeur par défaut (On / Off)")
            check.stateChanged.connect(self._on_edited)

            holder = QtWidgets.QWidget()
            holder_layout = QtWidgets.QHBoxLayout(holder)
            holder_layout.setContentsMargins(0, 0, 0, 0)
            holder_layout.setAlignment(QtCore.Qt.AlignCenter)
            holder_layout.addWidget(check)

            self.table.setCellWidget(row, self.DEFAULT, holder)

            return lambda: 1 if check.isChecked() else 0

        if kind == "enum":
            combo = QtWidgets.QComboBox()
            combo.addItems(entry["enum"])
            combo.setCurrentIndex(int(default))
            combo.setToolTip("Entrée par défaut")
            combo.currentIndexChanged.connect(self._on_edited)

            self.table.setCellWidget(row, self.DEFAULT, combo)

            return lambda: combo.currentIndex()

        if kind == "color":
            button = ColorButton(default)
            button.changed.connect(self._on_edited)

            self.table.setCellWidget(row, self.DEFAULT, button)

            return button.value

        # vector
        vector = VectorEdit(default)
        vector.changed.connect(self._on_edited)

        self.table.setCellWidget(row, self.DEFAULT, vector)

        return vector.value

    def _text(self, row, column):
        item = self.table.item(row, column)
        return item.text().strip() if item else ""

    def _selected_rows(self):
        return sorted({index.row() for index in self.table.selectionModel().selectedRows()})

    def _current_row(self):
        row = self.table.currentRow()
        return row if row >= 0 else None

    @staticmethod
    def _format(value):
        if value is None:
            return ""

        if isinstance(value, float):
            return f"{value:g}"

        return str(value)
