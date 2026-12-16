# ====================================================================================================================
# FACE BASE - GUIDES
# ====================================================================================================================
#
#   FaceGuides - shared guide class of the face modules (faceBrows, faceLips, faceEyelids): a root guide (the main
#   parent, ex: mainBrow / upperLip) and NAMED simple guides, all directly under the root (not a chain), in spatial
#   order along the root X (-X -> +X). Not a module itself (no 'Guides' class / MODULE_NAME here: never listed by
#   the registry or the UI library); each face module subclasses it and gives its guide names (guide_labels).
#
#   Guide names: guide_labels(extra) = the simple guide names, in order, after 'extra' additions (ex brows:
#   extra 0 -> in, mid01, out; extra 1 -> in, mid01, mid02, out). They are written in the data node 'guide{i}Name'
#   attributes (i = guide position, root 0), read by MainBuild: joints / ctrls named after them
#   (L_mainBrow_00_in_jnt). A name with a side prefix ('L_corner') gives that side (L_upperLip_00_corner_jnt).
#   The names are recomputed from the guide count (write_guide_labels: connect_guides, rename, add_guide), so a
#   duplicate / mirror / import gets them back.
#
#       guide_labels(extra)         - [simple guide names] after 'extra' additions (override per module)
#       face_part()                 - "upper" / "lower" from the module name (contains 'lower')
#       base_count(), step()        - simple guide count at creation / added by one add_guide
#       extra_count(count)          - additions matching a simple guide count
#       create_guide(parent, offset)- a guide asked under another guide of the module goes under the root
#       create_guides()             - the guides of guide_labels(0), spread along the root X, centered on it
#       add_guide(offset)           - one addition: the new named guide(s) inserted between their neighbours
#                                     (world midpoint), guides reordered / renamed, names rewritten
#       connect_guides(), rename()  - base behaviour + write_guide_labels
#       write_guide_labels()        - 'guide{i}Name' attributes of the current guide count
#
# ====================================================================================================================

from pathlib import Path

import maya.cmds as cmds

from ..simpleBase.guides import Guides as BaseGuides
from ..ui_schema import attribute_defs, load_ui_settings
from .... import log

_MODULE_DIR = Path(__file__).resolve().parent


class FaceGuides(BaseGuides):

    MODULE_DESCRIPTION = "Base des modules du visage : joints simples nommés sous un même parent + ruban sur une NURBS."
    DEFAULT_NAME = "Face"

    # Root only: the named simple guides are created by create_guides (guide_labels(0)).
    AUTO_GUIDES = 1

    # Distance between two simple guides at creation (local X of the root).
    GUIDE_SPACING = 1.0

    # Module attribute holding the name of guide i (MainBuild.GUIDE_NAME_ATTR).
    GUIDE_NAME_ATTR = "guide{}Name"

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), None, DEFAULT_NAME)

    # ======================================================
    # NAMES
    # ======================================================

    def guide_labels(self, extra=0):
        """Simple guide names in spatial order (-X -> +X) after 'extra' additions. Override per module."""

        return [f"guide{i + 1:02d}" for i in range(3 + extra)]

    def face_part(self):
        """"lower" when the module name contains 'lower' (lowerLip, lowerLid), else "upper"."""

        return "lower" if "lower" in str(getattr(self, "name", "") or "").lower() else "upper"

    def base_count(self):
        return len(self.guide_labels(0))

    def step(self):
        return max(1, len(self.guide_labels(1)) - self.base_count())

    def extra_count(self, count):
        """Additions matching 'count' simple guides (None when the count matches no layout)."""

        extra, rest = divmod(count - self.base_count(), self.step())

        return extra if extra >= 0 and not rest else None

    def simple_guides(self):
        return [guide for guide in self.guides if guide != self.root]

    def write_guide_labels(self):

        """
        'guide{i}Name' of each simple guide (i = its position, root 0) from guide_labels: created (string) when
        missing, unlocked, set. Nothing (warning) when the guide count matches no layout (guides edited by hand).
        """

        if not self.data_node or not cmds.objExists(self.data_node):
            return []

        extra = self.extra_count(len(self.simple_guides()))

        if extra is None:
            log.warning(f"{self.data_node} : {len(self.simple_guides())} guides, aucun nommage du module ne correspond.")
            return []

        labels = self.guide_labels(extra)

        for position, label in enumerate(labels, start=1):

            attr = self.GUIDE_NAME_ATTR.format(position)

            if not cmds.attributeQuery(attr, node=self.data_node, exists=True):
                cmds.addAttr(self.data_node, longName=attr, dataType="string")

            cmds.setAttr(f"{self.data_node}.{attr}", lock=False)
            cmds.setAttr(f"{self.data_node}.{attr}", label, type="string")

        return labels

    # ======================================================
    # GUIDES
    # ======================================================

    def create_guide(self, parent=None, offset=None):
        """Base create_guide, but every guide of the module goes under the root (flat, same parent)."""

        if parent and self.root and parent in self.guides and parent != self.root:
            parent = self.root

        return super().create_guide(parent=parent, offset=offset)

    def create_guides(self):

        """The simple guides of guide_labels(0) under the root, spread along its X, centered on it."""

        while len(self.simple_guides()) < self.base_count():
            if self.create_guide(parent=self.root) is None:
                break

        simple = self.simple_guides()
        count = len(simple)

        for i, guide in enumerate(simple):
            cmds.setAttr(f"{guide}.translate", (i - (count - 1) / 2.0) * self.GUIDE_SPACING, 0, 0)

    def add_guide(self, offset=None):

        """
        One addition (step() guides, ex: eyelids: one on each side): the names of guide_labels(extra + 1) that
        are new get a guide under the root, at the world middle of their neighbours in the new order; the guides
        are reordered (guides[]), renamed by position and their names rewritten. Returns the last new guide.
        Guides edited by hand (count matching no layout): base behaviour (one guide at the end).
        """

        simple = self.simple_guides()
        extra = self.extra_count(len(simple))

        if extra is None:
            log.warning(f"{self.data_node} : nombre de guides inattendu, guide ajouté au bout (non nommé).")
            return super().add_guide(offset=offset)

        old_labels = self.guide_labels(extra)
        new_labels = self.guide_labels(extra + 1)

        by_label = dict(zip(old_labels, simple))

        ordered = []
        created = []

        for label in new_labels:

            guide = by_label.get(label)

            if guide is None:
                guide = self.create_guide(parent=self.root)

                if guide is None:
                    return None

                created.append(guide)

            ordered.append(guide)

        for guide in created:
            self.place_between_neighbours(guide, ordered, created)

        # Positions of the new guides: their names change with the reorder (renamed by position).
        positions = [ordered.index(guide) + 1 for guide in created]

        self.guides = [self.root] + ordered

        self.reorder_guides()

        log.info(f"Guide(s) ajouté(s) à '{self.data_node}' : {', '.join(l for l in new_labels if l not in by_label)}")

        return self.guides[positions[-1]] if positions else None

    def place_between_neighbours(self, guide, ordered, created):

        """World position of 'guide': middle of its closest existing neighbours in 'ordered' (one side missing:
        GUIDE_SPACING beyond the other, along the root X)."""

        index = ordered.index(guide)

        def neighbour(step):
            i = index + step
            while 0 <= i < len(ordered):
                if ordered[i] not in created:
                    return ordered[i]
                i += step
            return None

        previous, following = neighbour(-1), neighbour(1)

        if previous and following:
            a = cmds.xform(previous, query=True, worldSpace=True, translation=True)
            b = cmds.xform(following, query=True, worldSpace=True, translation=True)
            cmds.xform(guide, worldSpace=True, translation=[(a[k] + b[k]) * 0.5 for k in range(3)])
            return

        reference = previous or following

        if reference:
            local = cmds.getAttr(f"{reference}.translate")[0]
            direction = 1 if previous else -1
            cmds.setAttr(f"{guide}.translate", local[0] + direction * self.GUIDE_SPACING, local[1], local[2])

    def reorder_guides(self):

        """
        guides[] reconnected in self.guides order, guide nodes renamed by position (temporary names first: no
        clash while positions move), names rewritten (rename -> write_guide_labels), locks back.
        """

        plug = f"{self.data_node}.guides"

        cmds.setAttr(plug, lock=False)

        for index in cmds.getAttr(plug, multiIndices=True) or []:
            element = f"{plug}[{index}]"

            for source in cmds.listConnections(element, source=True, destination=False, plugs=True) or []:
                cmds.disconnectAttr(source, element)

            cmds.removeMultiInstance(element, b=True)

        for index, guide in enumerate(self.guides):
            self.connect_message(guide, "guides", index)

        self.guides = [
            guide if guide == self.root else cmds.rename(guide, f"{guide.split('|')[-1]}_reorder_tmp")
            for guide in self.guides
        ]

        self.rename()
        self.lock_attributes()

    def connect_guides(self):
        """Base connection (root, guides[]), then the guide names of the current count."""

        super().connect_guides()
        self.write_guide_labels()

    def rename(self, name=None, side=None, index=None):
        """Base rename, then the guide names (they may depend on the module name: upper / lower)."""

        super().rename(name=name, side=side, index=index)
        self.write_guide_labels()
