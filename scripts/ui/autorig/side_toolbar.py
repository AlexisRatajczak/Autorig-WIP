from PySide6 import QtWidgets, QtCore


# ==========================================================
# SIDE TOOLBAR (Rig, Shapes, Skin, Blendshape, RBF tabs)
# ==========================================================
#
#   area = ToolbarArea(main_content)
#   area.add_page("💾", "Import/Export", SomePanel())
#
#   The toolbar (right) shows one button per page; a button opens its page in
#   the sliding panel (width animated + page faded in), clicking it again closes
#   it (width animated + faded out). Switching page fades the new one in.
#   No page = no toolbar shown.
#
# ==========================================================


class SideToolbar(QtWidgets.QFrame):

    """Vertical column of page buttons (#Toolbar style of theme.py)."""

    pageRequested = QtCore.Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("Toolbar")
        self.setFixedWidth(55)

        self.buttons = {}

        self.layout_ = QtWidgets.QVBoxLayout(self)
        self.layout_.addStretch()

    def add_button(self, icon, name, tooltip=None):
        """Button 'icon' (text / emoji) opening the page 'name', added above the stretch."""

        button = QtWidgets.QPushButton(icon)
        button.setCheckable(True)
        button.setToolTip(tooltip or name)
        button.clicked.connect(lambda checked=False, n=name: self.pageRequested.emit(n))

        self.layout_.insertWidget(self.layout_.count() - 1, button)
        self.buttons[name] = button

        return button

    def set_current(self, name):
        """Check the button of the open page (None = all unchecked)."""

        for page, button in self.buttons.items():
            button.setChecked(page == name)


class SidePanel(QtWidgets.QFrame):

    """Stack of the pages shown by the toolbar, with a fade when a page appears / disappears."""

    FADE_DURATION = 220

    def __init__(self, parent=None):
        super().__init__(parent)

        self.pages = {}

        self.setMinimumWidth(0)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

        self.stack = QtWidgets.QStackedWidget()

        # Opacity effect only enabled while fading (an always-on effect slows the
        # redraw of big pages and can blur their text).
        self.opacity_effect = QtWidgets.QGraphicsOpacityEffect(self.stack)
        self.opacity_effect.setOpacity(1.0)
        self.opacity_effect.setEnabled(False)
        self.stack.setGraphicsEffect(self.opacity_effect)

        self.fade_animation = QtCore.QPropertyAnimation(self.opacity_effect, b"opacity", self)
        self.fade_animation.setDuration(self.FADE_DURATION)
        self.fade_animation.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        self.fade_animation.finished.connect(self._fade_finished)

        # The pages sit in a scroll area: the splitter sees a ~0 minimum width, so the
        # width animation can go through every value (a page with a big minimum width,
        # ex. the color palette, made the panel jump open instead of sliding). The page
        # is clipped while the panel slides, and scrolls vertically when it is too tall.
        self.scroll_area = QtWidgets.QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.scroll_area.setMinimumWidth(1)
        self.scroll_area.setWidget(self.stack)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self.scroll_area)

    def minimumSizeHint(self):
        """No minimum width for the splitter: the slide animation stays smooth."""

        return QtCore.QSize(0, super().minimumSizeHint().height())

    def add_page(self, name, widget):
        self.pages[name] = widget
        self.stack.addWidget(widget)
        return widget

    def set_page(self, name, fade=True):
        """Show the page 'name', faded in."""

        if name not in self.pages:
            return

        self.stack.setCurrentWidget(self.pages[name])

        if fade:
            self.fade(0.0, 1.0)

    def fade(self, start, end):
        self.fade_animation.stop()
        self.opacity_effect.setEnabled(True)
        self.opacity_effect.setOpacity(start)
        self.fade_animation.setStartValue(start)
        self.fade_animation.setEndValue(end)
        self.fade_animation.start()

    def fade_out(self):
        self.fade(self.opacity_effect.opacity() if self.opacity_effect.isEnabled() else 1.0, 0.0)

    def _fade_finished(self):
        """Fully visible again: the effect is turned off (crisp, fast redraw)."""

        if self.fade_animation.endValue() >= 1.0:
            self.opacity_effect.setEnabled(False)


class ToolbarArea(QtWidgets.QWidget):

    """
    'content' | sliding panel | toolbar. Pages are added with add_page(); the panel
    opens / closes with an animation like the Rig tab.
    """

    PANEL_WIDTH = 320

    pageChanged = QtCore.Signal(object)

    def __init__(self, content, parent=None, panel_width=None):
        super().__init__(parent)

        self.panel_width = panel_width or self.PANEL_WIDTH
        self.current_page = None

        self.toolbar = SideToolbar()
        self.side_panel = SidePanel()

        self.splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.splitter.addWidget(content)
        self.splitter.addWidget(self.side_panel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setCollapsible(0, False)
        self.splitter.setCollapsible(1, True)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        layout.addWidget(self.splitter)
        layout.addWidget(self.toolbar)

        self.animation = QtCore.QVariantAnimation(self)
        self.animation.setDuration(300)
        self.animation.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        self.animation.valueChanged.connect(self._set_panel_width)

        self.toolbar.pageRequested.connect(self.show_page)

        self._update_visibility()
        self.splitter.setSizes([1100, 0])

    # ------------------------------------------------------
    # PAGES
    # ------------------------------------------------------

    def add_page(self, icon, name, widget, tooltip=None):
        """Add the page 'name' (button 'icon' in the toolbar). Returns the widget."""

        self.side_panel.add_page(name, widget)
        self.toolbar.add_button(icon, name, tooltip)
        self._update_visibility()

        return widget

    def page(self, name):
        return self.side_panel.pages.get(name)

    def show_page(self, name):
        """Open 'name' in the panel; the open page clicked again closes the panel."""

        if self.current_page == name:
            self.close_panel()
            return

        self.side_panel.set_page(name)
        opened = self.current_page is not None

        self.current_page = name
        self.toolbar.set_current(name)
        self.pageChanged.emit(name)

        if not opened:
            self._animate(self.panel_width)

    def close_panel(self):
        if self.current_page is None:
            return

        self.current_page = None
        self.toolbar.set_current(None)
        self.pageChanged.emit(None)
        self.side_panel.fade_out()
        self._animate(0)

    # ------------------------------------------------------
    # ANIMATION
    # ------------------------------------------------------

    def _update_visibility(self):
        has_pages = bool(self.side_panel.pages)
        self.toolbar.setVisible(has_pages)
        self.side_panel.setVisible(has_pages)

    def _animate(self, target):
        self.animation.stop()
        self.animation.setStartValue(self.splitter.sizes()[1])
        self.animation.setEndValue(target)
        self.animation.start()

    def _set_panel_width(self, value):
        total = sum(self.splitter.sizes())
        width = int(value)
        self.splitter.setSizes([max(0, total - width), width])
