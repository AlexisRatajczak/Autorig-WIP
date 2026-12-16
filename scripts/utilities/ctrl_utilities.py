import maya.cmds as cmds


def create_neg_offset(ctrl, translate=True, rotate=False, scale=False):

    if not cmds.objExists(ctrl):
        cmds.error(f"{ctrl} n'existe pas")

    # ---------------------------------------------------
    # BASE OFFSET
    # ---------------------------------------------------
    parent = cmds.listRelatives(ctrl, parent=True)

    current_parent = parent[0] if parent else None

    top_offset = None
    last_offset = None

    # ---------------------------------------------------
    # SCALE OFFSET 
    # ---------------------------------------------------
    if scale:

        neg_scale_offset = f"{ctrl}_neg_scale_offset"
        if not cmds.objExists(neg_scale_offset):
            neg_scale_offset = cmds.group(empty=True, name=neg_scale_offset)
            cmds.matchTransform(neg_scale_offset, ctrl)
            if current_parent:
                cmds.parent(neg_scale_offset, current_parent)

        top_offset = neg_scale_offset
        last_offset = neg_scale_offset
        invert_md = cmds.createNode("multiplyDivide", name=f"{ctrl}_scale_invert_MD")
        scale_md = cmds.createNode("multiplyDivide", name=f"{ctrl}_scale_neg_MD")
        cmds.setAttr(f"{invert_md}.operation", 2)

        for axis in "XYZ":
            cmds.connectAttr(f"{ctrl}.scale{axis}", f"{invert_md}.input2{axis}", force=True)
            cmds.setAttr(f"{invert_md}.input1{axis}", 1)
            cmds.connectAttr(f"{invert_md}.output{axis}", f"{scale_md}.input1{axis}", force=True)
            cmds.setAttr(f"{scale_md}.input2{axis}", 1)
            cmds.connectAttr(f"{scale_md}.output{axis}", f"{neg_scale_offset}.scale{axis}", force=True)

    # ---------------------------------------------------
    # ROTATE OFFSET 
    # ---------------------------------------------------
    if rotate:

        rotate_orders = {
            0: 5,
            1: 4,
            2: 3,
            3: 2,
            4: 1,
            5: 0
        }

        ctrl_ro = cmds.getAttr(f"{ctrl}.rotateOrder")
        neg_ro = rotate_orders[ctrl_ro]
        neg_rotate_offset = f"{ctrl}_neg_rotate_offset"

        if not cmds.objExists(neg_rotate_offset):
            neg_rotate_offset = cmds.group(empty=True, name=neg_rotate_offset)
            cmds.matchTransform(neg_rotate_offset, ctrl)

            if last_offset:
                cmds.parent(neg_rotate_offset, last_offset)

            elif current_parent:
                cmds.parent(neg_rotate_offset, current_parent)

        cmds.setAttr(f"{neg_rotate_offset}.rotateOrder", neg_ro)

        if not top_offset:
            top_offset = neg_rotate_offset

        last_offset = neg_rotate_offset
        md_r = cmds.createNode("multiplyDivide", name=f"{ctrl}_rotate_neg_MD")

        for axis in "XYZ":
            cmds.connectAttr(f"{ctrl}.rotate{axis}", f"{md_r}.input1{axis}", force=True)
            cmds.setAttr(f"{md_r}.input2{axis}", -1)
            cmds.connectAttr(f"{md_r}.output{axis}", f"{neg_rotate_offset}.rotate{axis}", force=True)

    # ---------------------------------------------------
    # TRANSLATE OFFSET 
    # ---------------------------------------------------

    if translate:
        neg_translate_offset = f"{ctrl}_neg_translate_offset"

        if not cmds.objExists(neg_translate_offset):
            neg_translate_offset = cmds.group(empty=True, name=neg_translate_offset)
            cmds.matchTransform(neg_translate_offset, ctrl)

            if last_offset:
                cmds.parent(neg_translate_offset, last_offset)

            elif current_parent:
                cmds.parent(neg_translate_offset, current_parent)

        if not top_offset:
            top_offset = neg_translate_offset

        cmds.parent(ctrl, neg_translate_offset)
        translate_md = cmds.createNode("multiplyDivide", name=f"{ctrl}_translate_neg_MD")

        for axis in "XYZ":
            cmds.connectAttr(f"{ctrl}.translate{axis}", f"{translate_md}.input1{axis}", force=True)
            cmds.setAttr(f"{translate_md}.input2{axis}", -1)
            cmds.connectAttr(f"{translate_md}.output{axis}", f"{neg_translate_offset}.translate{axis}", force=True)

    return top_offset