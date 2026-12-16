# ====================================================================================================================
# CHANNEL SETTINGS WIDGET
# ====================================================================================================================
#
#   Guide settings widget of the 'channelSettings' setting (schema widget "channels"): lock / hide / limits of the
#   translate / rotate / scale channels and visibility of the module ctrls. Value: the stored JSON string
#   (channel_settings.dump). Exposed by settings_widgets (settings_widgets.ChannelSettingsWidget).
#
#                   Lock  Hide   Min            Max
#       Translate   [~]   [~]                               <- group: toggles X / Y / Z
#         X         [ ]   [ ]   [ ] -1.000     [ ] 1.000    <- limit checkbox + value (greyed while off)
#         ...
#       Visibility  [ ]   [ ]                               <- no limit
#
#   Each row: channel_settings.CHANNELS. The value of a limit turned off is kept in the field (not stored).
#
# ====================================================================================================================

from importlib import reload

from PySide6 import QtWidgets, QtCore

from . import channel_settings

reload(channel_settings)


# Value shown in a limit field before it is used: (min, max) per group.
DEFAULT_LIMITS = {
    "Translate": (-1.0, 1.0),
    "Rotate": (-90.0, 90.0),
    "Scale": (0.01, 2.0),
}

UNITS = {
    "Translate": "unités de la scène",
    "Rotate": "degrés",
    "Scale": "facteur",
}


class _ChannelRow(object):

    """Widgets of one channel: lock / hide checkboxes, min / max limit checkbox + field."""

    def __init__(self, key, group):

        self.key = key
        self.group = group

        self.lock = QtWidgets.QCheckBox()
        self.hide = QtWidgets.QCheckBox()

        self.lock.setToolTip(f"Lock {channel_settings.ATTRIBUTES[key]} (grisé dans la channel box)")
        self.hide.setToolTip(f"Hide {channel_settings.ATTRIBUTES[key]} (non keyable, absent de la channel box)")

        self.limits = {}

        if key not in channel_settings.LIMIT_FLAGS:
            return

        defaults = DEFAULT_LIMITS[group]

        for side, default in (("min", defaults[0]), ("max", defaults[1])):

            check = QtWidgets.QCheckBox()
            check.setToolTip(f"Limite {side} de {channel_settings.ATTRIBUTES[key]} ({UNITS[group]})")

            spin = QtWidgets.QDoubleSpinBox()
            spin.setRange(-1e6, 1e6)
            spin.setDecimals(3)
            spin.setValue(default)
            spin.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
            spin.setMinimumWidth(64)
            spin.setEnabled(False)
            spin.setToolTip(UNITS[group])

            self.limits[side] = (check, spin)

    def get(self):

        value = {"lock": self.lock.isChecked(), "hide": self.hide.isChecked(), "min": None, "max": None}

        for side, (check, spin) in self.limits.items():
            if check.isChecked():
                value[side] = spin.value()

        return value

    def set(self, value):

        self.lock.setChecked(bool(value.get("lock")))
        self.hide.setChecked(bool(value.get("hide")))

        for side, (check, spin) in self.limits.items():

            limit = value.get(side)

            check.setChecked(limit is not None)
            spin.setEnabled(limit is not None)

            # Limit off: the field keeps the last value typed (reused when the limit is turned on again).
            if limit is not None:
                spin.setValue(float(limit))


class ChannelSettingsWidget(QtWidgets.QWidget):

    """
    Lock / hide / limits of tx ty tz rx ry rz sx sy sz v for the module ctrls (setting 'channelSettings').
    Group checkboxes (Translate / Rotate / Scale) toggle their 3 axes (partial state when mixed). 'changed'
    emits the stored JSON string after each change (checkbox click, limit field committed).
    """

    changed = QtCore.Signal(object)

    def __init__(self, value=None, parent=None):
        super().__init__(parent)

        self._loading = False
        self._last_value = None

        self.rows = {}
        self.group_checks = {}

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(2)

        for column, text in enumerate(("", "Lock", "Hide", "Min", "", "Max", "")):
            if text:
                label = QtWidgets.QLabel(text)
                label.setStyleSheet("QLabel { color: #999; }")
                grid.addWidget(label, 0, column, 1, 2 if text in ("Min", "Max") else 1, QtCore.Qt.AlignLeft)

        line = 1

        for group, keys in channel_settings.GROUPS:

            single = len(keys) == 1

            if single:
                # Visibility: one row, no group checkboxes.
                row = _ChannelRow(keys[0], group)
                self.rows[keys[0]] = row
                self._add_row(grid, line, group, row, bold=True)
                line += 1
                continue

            title = QtWidgets.QLabel(group)
            font = title.font()
            font.setBold(True)
            title.setFont(font)
            grid.addWidget(title, line, 0)

            group_lock = QtWidgets.QCheckBox()
            group_hide = QtWidgets.QCheckBox()
            group_lock.setToolTip(f"Lock {group} X / Y / Z")
            group_hide.setToolTip(f"Hide {group} X / Y / Z")

            grid.addWidget(group_lock, line, 1, QtCore.Qt.AlignCenter)
            grid.addWidget(group_hide, line, 2, QtCore.Qt.AlignCenter)

            self.group_checks[group] = {"lock": group_lock, "hide": group_hide, "keys": keys}

            group_lock.clicked.connect(lambda checked=False, g=group: self._toggle_group(g, "lock"))
            group_hide.clicked.connect(lambda checked=False, g=group: self._toggle_group(g, "hide"))

            line += 1

            for key in keys:
                row = _ChannelRow(key, group)
                self.rows[key] = row
                self._add_row(grid, line, f"   {key[-1].upper()}", row)
                line += 1

        grid.setColumnStretch(7, 1)
        layout.addLayout(grid)

        # Buttons
        buttons = QtWidgets.QHBoxLayout()

        self.lock_hide_scale_button = QtWidgets.QPushButton("Lock + Hide Scale")
        self.lock_hide_scale_button.setToolTip("Lock et hide sx / sy / sz (cas courant d'un ctrl FK)")

        self.reset_button = QtWidgets.QPushButton("Reset")
        self.reset_button.setToolTip("Tout déverrouiller, tout afficher, aucune limite")

        buttons.addWidget(self.lock_hide_scale_button)
        buttons.addStretch()
        buttons.addWidget(self.reset_button)
        layout.addLayout(buttons)

        self.lock_hide_scale_button.clicked.connect(self.lock_hide_scale)
        self.reset_button.clicked.connect(self.reset)

        self.set_value(value)

    def _add_row(self, grid, line, text, row, bold=False):

        label = QtWidgets.QLabel(text)

        if bold:
            font = label.font()
            font.setBold(True)
            label.setFont(font)

        grid.addWidget(label, line, 0)
        grid.addWidget(row.lock, line, 1, QtCore.Qt.AlignCenter)
        grid.addWidget(row.hide, line, 2, QtCore.Qt.AlignCenter)

        row.lock.toggled.connect(self._on_changed)
        row.hide.toggled.connect(self._on_changed)

        for column, side in ((3, "min"), (5, "max")):

            if side not in row.limits:
                continue

            check, spin = row.limits[side]

            grid.addWidget(check, line, column)
            grid.addWidget(spin, line, column + 1)

            check.toggled.connect(lambda state, s=spin: self._on_limit_toggled(s, state))
            spin.editingFinished.connect(self._on_changed)

    # --------------------------------------------------
    # VALUE
    # --------------------------------------------------

    def set_value(self, value):
        """Show the stored value (JSON string / dict). Nothing emitted."""

        settings = channel_settings.parse(value)
        stored = channel_settings.dump(settings)

        if stored == self._last_value:
            return

        self._last_value = stored
        self._loading = True

        try:
            for key, row in self.rows.items():
                row.set(settings[key])
        finally:
            self._loading = False

        self._update_groups()

    def get_value(self):
        """Stored JSON string ('' when nothing is locked / hidden / limited)."""

        return channel_settings.dump({key: row.get() for key, row in self.rows.items()})

    # --------------------------------------------------
    # EDIT
    # --------------------------------------------------

    def lock_hide_scale(self):
        """Lock + hide the 3 scale channels."""

        self._set_channels(("sx", "sy", "sz"), lock=True, hide=True)

    def reset(self):
        """Everything unlocked, shown, no limit (emitted: not through set_value, which never emits)."""

        self._loading = True

        try:
            for row in self.rows.values():
                row.set(channel_settings.default_channel())
        finally:
            self._loading = False

        self._on_changed()

    def _toggle_group(self, group, kind):
        """Group checkbox clicked: its 3 axes all on, unless they already all are (then all off)."""

        keys = self.group_checks[group]["keys"]
        state = not all(getattr(self.rows[key], kind).isChecked() for key in keys)

        self._set_channels(keys, **{kind: state})

    def _set_channels(self, keys, **values):

        self._loading = True

        try:
            for key in keys:
                for kind, state in values.items():
                    getattr(self.rows[key], kind).setChecked(state)
        finally:
            self._loading = False

        self._on_changed()

    def _on_limit_toggled(self, spin, state):

        spin.setEnabled(state)
        self._on_changed()

    def _on_changed(self, *args):

        if self._loading:
            return

        self._update_groups()
        self._emit()

    def _emit(self):

        value = self.get_value()

        if value != self._last_value:
            self._last_value = value
            self.changed.emit(value)

    def _update_groups(self):
        """Group checkboxes: checked (all 3 axes), partial (some), unchecked (none)."""

        for group, data in self.group_checks.items():

            for kind in ("lock", "hide"):

                states = [getattr(self.rows[key], kind).isChecked() for key in data["keys"]]
                check = data[kind]

                check.blockSignals(True)

                if all(states):
                    check.setCheckState(QtCore.Qt.Checked)
                elif any(states):
                    check.setCheckState(QtCore.Qt.PartiallyChecked)
                else:
                    check.setCheckState(QtCore.Qt.Unchecked)

                check.blockSignals(False)
