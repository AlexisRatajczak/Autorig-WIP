# ====================================================================================================================
# CORRECTIVE BASE - GUIDES
# ====================================================================================================================
#
#   CorrectiveGuidesMixin - corrective guides of a limb module (arm, legBiped, clavicle, finger, foot). Put it FIRST
#                           in the bases (class Guides(CorrectiveGuidesMixin, LimbGuides)) and give CORRECTIVE_LAYOUT.
#   Guides                - 'Corrective_Base' module (BaseGuides): 2 guides, a corrective ctrl + joint each, with the
#                           corrective guide shape. ATTRIBUTES from attributes.json (merged with simpleBase/).
#
#   CORRECTIVE GUIDES (always created; the 'correctives' setting drives their visibility + hiddenInOutliner)
#       '{module}_{guide label}_{direction}_corrective_PIVOT' under the chain guide they correct, diamond + pin shape
#       (corrective_utilities.add_guide_shape), placed around the guide on the corrective direction (pin = local +Y).
#       Connected to the data node multi message 'correctiveGuides'; each holds correctiveIndex (chain guide
#       position), correctiveKind (corrective_utilities.KINDS) and correctiveDirection (in / out / up / down /
#       front / back), read by the builder.
#       Synced with the layout at creation and when a chain guide is added; 'correctives' shows / hides them
#       (update_corrective_display, from set_attribute and the Paste Settings hook settings_pasted). Seen as
#       pivot guides by the base machinery (get_pivot_guides / create_pivot_guides): renamed, duplicated, mirrored
#       and exported with the module. PIVOT_SETTINGS: settings applied before the pivot guides are rebuilt.
#
#   CORRECTIVE_LAYOUT   ((guide position, kind, directions), ...): position < 0 counts from the end; override
#                       get_corrective_layout(count) for a layout depending on the guide count (finger, foot).
#
#   CorrectiveGuidesMixin
#       LAYOUT          get_corrective_layout, correctives_enabled, corrective_key
#       GUIDES          get_corrective_guides, sync_corrective_guides, update_corrective_display, create_corrective_guide,
#                       place_corrective_guide, corrective_guide_name, get_guide_label, connect_corrective_guides
#       BASE HOOKS      create_pivot_guides, get_pivot_guides, rename, set_attribute, settings_pasted, add_guide,
#                       get_message_targets
#
# ====================================================================================================================

from pathlib import Path

import maya.cmds as cmds
import maya.mel as mel

from ..simpleBase.guides import Guides as BaseGuides
from ..ui_schema import attribute_defs, load_ui_settings
from ....utilities import corrective_utilities
from .... import log

from importlib import reload

reload(corrective_utilities)

_MODULE_DIR = Path(__file__).resolve().parent


class CorrectiveGuidesMixin(object):

    # Data node settings: on / off switch, corrective guides (multi message).
    CORRECTIVE_ATTR = "correctives"
    CORRECTIVE_GUIDES_ATTR = "correctiveGuides"

    # Attributes stored on each corrective guide (read by the builder).
    INDEX_ATTR = "correctiveIndex"
    KIND_ATTR = "correctiveKind"
    DIRECTION_ATTR = "correctiveDirection"

    # ((guide position, kind, directions), ...): see get_corrective_layout.
    CORRECTIVE_LAYOUT = ()

    # Corrective guide shape half size, distance from its joint (x the mean length of the bones around it).
    CORRECTIVE_GUIDE_SIZE = 0.5
    CORRECTIVE_GUIDE_DISTANCE = 0.25

    # Settings applied before the pivot guides are rebuilt (duplicate / mirror / import): they decide which exist.
    PIVOT_SETTINGS = ("correctives",)

    # --------------------------------------------------
    # LAYOUT
    # --------------------------------------------------

    def get_corrective_layout(self, count=None):

        """
        [(guide position, kind, directions)] for a chain of 'count' guides (current guides by default), from
        CORRECTIVE_LAYOUT (negative positions from the end), positions out of the chain left out.
        """

        count = len(self.guides) if count is None else count

        layout = []

        for position, kind, directions in self.CORRECTIVE_LAYOUT:

            position = position + count if position < 0 else position

            if 0 <= position < count:
                layout.append((position, kind, tuple(directions)))

        return layout

    def correctives_enabled(self):
        """'correctives' setting of the data node."""

        plug = f"{self.data_node}.{self.CORRECTIVE_ATTR}" if self.data_node else None

        return bool(plug and cmds.objExists(plug) and cmds.getAttr(plug))

    @staticmethod
    def corrective_key(position, direction):
        """Key of a corrective guide (pivot guide key): '{position:02d}_{direction}'."""

        return f"{int(position):02d}_{direction}"

    # --------------------------------------------------
    # GUIDES
    # --------------------------------------------------

    def get_corrective_guides(self):

        """{key: guide} of the corrective guides connected to 'correctiveGuides' (corrective_key of their attributes)."""

        guides = {}

        plug = f"{self.data_node}.{self.CORRECTIVE_GUIDES_ATTR}" if self.data_node else None

        if not plug or not cmds.objExists(plug):
            return guides

        for index in cmds.getAttr(plug, multiIndices=True) or []:

            for node in cmds.listConnections(f"{plug}[{index}]", source=True, destination=False) or []:

                if not cmds.attributeQuery(self.INDEX_ATTR, node=node, exists=True):
                    continue

                key = self.corrective_key(cmds.getAttr(f"{node}.{self.INDEX_ATTR}"), cmds.getAttr(f"{node}.{self.DIRECTION_ATTR}"))
                guides[key] = node

        return guides

    def sync_corrective_guides(self):

        """
        Match the corrective guides to the layout: every one of get_corrective_layout() always exists (missing ones
        created and placed, the others deleted), 'correctives' only shows / hides them (update_corrective_display).
        Returns {key: guide}.
        """

        if not self.data_node or not cmds.objExists(self.data_node):
            return {}

        existing = self.get_corrective_guides()

        wanted = []

        for position, kind, directions in self.get_corrective_layout():
            for direction in directions:
                wanted.append((self.corrective_key(position, direction), position, kind, direction))

        wanted_keys = {key for key, _, _, _ in wanted}

        for key, node in existing.items():
            if key not in wanted_keys and cmds.objExists(node):
                cmds.delete(node)

        guides = {}

        for key, position, kind, direction in wanted:

            node = existing.get(key)

            if not node or not cmds.objExists(node):
                node = self.create_corrective_guide(position, kind, direction)

            if node:
                guides[key] = node

        self.connect_corrective_guides(list(guides.values()))
        self.update_corrective_display(guides.values())

        return guides

    def update_corrective_display(self, guides=None):

        """
        Show / hide the corrective guides with 'correctives': visibility connected to the data node setting (live,
        whatever sets it: UI, paste, setAttr), hiddenInOutliner set to its opposite, outliners refreshed.
        """

        if not self.data_node or not cmds.objExists(self.data_node):
            return

        guides = list(self.get_corrective_guides().values() if guides is None else guides)
        source = f"{self.data_node}.{self.CORRECTIVE_ATTR}"

        if not cmds.objExists(source):
            return

        hidden = not self.correctives_enabled()

        for node in guides:

            if not cmds.objExists(node):
                continue

            plug = f"{node}.visibility"

            if source not in (cmds.listConnections(plug, source=True, destination=False, plugs=True) or []):
                cmds.setAttr(plug, lock=False)
                cmds.connectAttr(source, plug, force=True)

            cmds.setAttr(f"{node}.hiddenInOutliner", hidden)

        if not cmds.about(batch=True):
            try:
                mel.eval("AEdagNodeCommonRefreshOutliners();")
            except Exception:
                pass

    def connect_corrective_guides(self, guides):
        """Reconnect 'correctiveGuides' densely to 'guides' (previous connections removed)."""

        plug = f"{self.data_node}.{self.CORRECTIVE_GUIDES_ATTR}"

        if not cmds.objExists(plug):
            return

        cmds.setAttr(plug, lock=False)

        for index in cmds.getAttr(plug, multiIndices=True) or []:
            cmds.removeMultiInstance(f"{plug}[{index}]", b=True)

        for index, node in enumerate(guides):
            cmds.connectAttr(f"{node}.message", f"{plug}[{index}]", force=True)

    def get_guide_label(self, position):
        """Name of chain guide 'position' ('guide{i}Name', sanitized), else its index '{i:02d}'."""

        plug = f"{self.data_node}.guide{position}Name"

        if self.data_node and cmds.objExists(plug):

            raw = cmds.getAttr(plug) or ""
            label = "".join(char if char.isalnum() else "_" for char in raw.strip()).strip("_")

            if label:
                return label

        return f"{position:02d}"

    def corrective_guide_name(self, position, direction):
        """'{module}_{guide label}_{direction}_corrective_PIVOT'."""

        return f"{self.module_name}_{self.get_guide_label(position)}_{direction}_corrective_PIVOT"

    def create_corrective_guide(self, position, kind, direction):

        """
        Corrective guide of chain guide 'position' (kind / direction stored on it), corrective shape, under
        that guide, placed by place_corrective_guide. Returns it, or None without that guide.
        """

        if position >= len(self.guides) or not cmds.objExists(self.guides[position]):
            return None

        node = cmds.createNode("transform", name=self.corrective_guide_name(position, direction))

        corrective_utilities.add_guide_shape(node, size=self.CORRECTIVE_GUIDE_SIZE)

        cmds.addAttr(node, longName=self.INDEX_ATTR, attributeType="long")
        cmds.addAttr(node, longName=self.KIND_ATTR, dataType="string")
        cmds.addAttr(node, longName=self.DIRECTION_ATTR, dataType="string")

        cmds.setAttr(f"{node}.{self.INDEX_ATTR}", position)
        cmds.setAttr(f"{node}.{self.KIND_ATTR}", kind, type="string")
        cmds.setAttr(f"{node}.{self.DIRECTION_ATTR}", direction, type="string")

        node = cmds.parent(node, self.guides[position])[0]

        self.place_corrective_guide(node, position, kind, direction)

        return node

    def place_corrective_guide(self, node, position, kind, direction):

        """
        World placement of a corrective guide: its chain guide moved on the corrective direction
        (corrective_utilities.direction_vector, chain frame of the guides) by CORRECTIVE_GUIDE_DISTANCE x the mean
        length of the bones around it; X = bone axis, Y = the direction.
        """

        positions = [cmds.xform(guide, query=True, worldSpace=True, translation=True) for guide in self.guides]
        guide_matrix = cmds.xform(self.guides[position], query=True, worldSpace=True, matrix=True)

        aim, up = corrective_utilities.chain_frame(positions, position, guide_matrix)

        flex = None

        if position > 0:
            flex = [positions[position - 1][k] - positions[position][k] for k in range(3)]

        invert_plug = f"{self.data_node}.invertCurl"
        invert = bool(cmds.objExists(invert_plug) and cmds.getAttr(invert_plug))

        vector = corrective_utilities.direction_vector(kind, direction, aim, up, positions[position], flex, invert)

        lengths = []

        for other in (position - 1, position + 1):
            if 0 <= other < len(positions):
                lengths.append(sum((positions[other][k] - positions[position][k]) ** 2 for k in range(3)) ** 0.5)

        distance = self.CORRECTIVE_GUIDE_DISTANCE * (sum(lengths) / len(lengths) if lengths else 4.0)

        point = [positions[position][k] + vector[k] * distance for k in range(3)]

        cmds.xform(node, worldSpace=True, matrix=corrective_utilities.frame_matrix(point, aim, vector))

    # --------------------------------------------------
    # BASE HOOKS
    # --------------------------------------------------

    def create_pivot_guides(self):
        """Base pivot guides, then the corrective guides (sync_corrective_guides). Returns {key: guide}."""

        pivots = super().create_pivot_guides()
        pivots.update(self.sync_corrective_guides())

        return pivots

    def get_pivot_guides(self):
        """Base pivot guides + the corrective guides (unless renaming: the base rename only knows PIVOT_GUIDES)."""

        pivots = super().get_pivot_guides()

        if not getattr(self, "_skip_corrective_pivots", False):
            pivots.update(self.get_corrective_guides())

        return pivots

    def rename(self, name=None, side=None, index=None):
        """Base rename, then each corrective guide renamed after the new module name."""

        self._skip_corrective_pivots = True

        try:
            super().rename(name, side, index)
        finally:
            self._skip_corrective_pivots = False

        for node in self.get_corrective_guides().values():
            cmds.rename(node, self.corrective_guide_name(
                cmds.getAttr(f"{node}.{self.INDEX_ATTR}"), cmds.getAttr(f"{node}.{self.DIRECTION_ATTR}")
            ))

    def set_attribute(self, attribute, value):
        """Base set_attribute, then the corrective guides synced and shown / hidden when 'correctives' changes."""

        result = super().set_attribute(attribute, value)

        if result and attribute == self.CORRECTIVE_ATTR:
            self.sync_corrective_guides()

        return result

    def settings_pasted(self, attributes):
        """Paste Settings hook (module_clipboard.paste_settings): corrective guides shown / hidden if pasted."""

        if self.CORRECTIVE_ATTR in attributes:
            self.sync_corrective_guides()

    def add_guide(self, offset=None):
        """Base add_guide, then the corrective guides synced (a new guide may change the layout: finger, foot)."""

        guide = super().add_guide(offset)

        if guide:
            self.sync_corrective_guides()

        return guide

    def get_message_targets(self):
        """Base message targets without 'correctiveGuides' (rebuilt with the module, as pivot guides)."""

        targets = super().get_message_targets()
        targets.pop(self.CORRECTIVE_GUIDES_ATTR, None)

        return targets


class Guides(BaseGuides):

    MODULE_NAME = "Corrective_Base"

    MODULE_DESCRIPTION = (
        "Correctives : 2 guides, un ctrl + joint chacun sous un groupe '_rbf_grp' (à piloter par un RBF), "
        "qui suivent le joint du guide parent."
    )
    DEFAULT_NAME = "Corrective"

    AUTO_GUIDES = 2
    MAX_GUIDES = 2

    # Second guide next to the first one.
    ADD_GUIDE_OFFSET = {"translate": (0, 0, 2)}

    CORRECTIVE_GUIDE_SIZE = 0.5

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)

    def create_guide(self, parent=None, offset=None):
        """Base guide with the corrective shape instead of the cube / axes."""

        guide = super().create_guide(parent=parent, offset=offset)

        if guide:
            cmds.delete(cmds.listRelatives(guide, shapes=True, fullPath=True) or [])
            corrective_utilities.add_guide_shape(guide, size=self.CORRECTIVE_GUIDE_SIZE)

        return guide

    def create_root(self, radius=0.5, parent=None):
        """Base root guide without its sphere: corrective shape only."""

        root = super().create_root(radius=radius, parent=parent)

        surfaces = cmds.listRelatives(root, shapes=True, type="nurbsSurface", fullPath=True) or []

        if surfaces:
            cmds.delete(surfaces)

        return root
