import maya.cmds as cmds

#LOAD DATA
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "rig_config.json"

with open(CONFIG, "r") as f:
    project_data = json.load(f)

# -------------------------------------------------------------------------------------------------
# -------------------------------------------- RESET CTRL -----------------------------------------
# -------------------------------------------------------------------------------------------------
def reset_ctrl(ctrl):
    attrs = cmds.listAttr(ctrl, keyable=True) or []
    attrs += cmds.listAttr(ctrl, channelBox=True) or []

    attrs = list(set(attrs))

    for attr in attrs:
        full_attr = f"{ctrl}.{attr}"

        if not cmds.objExists(full_attr):
            continue
        if cmds.getAttr(full_attr, lock=True):
            continue

        try:
            default = cmds.attributeQuery(attr, node=ctrl, listDefault=True)
            if default:
                cmds.setAttr(full_attr, default[0])
        except:
            pass

# -------------------------------------------------------------------------------------------------
# -------------------------------------------- MIRROR CTRL ----------------------------------------
# -------------------------------------------------------------------------------------------------
def mirror_ctrl(ctrl):
    if not cmds.objExists(ctrl):
        return

    if ctrl.startswith('L_'):
        suffix = 'L_'
        suffix_target = 'R_'
    elif ctrl.startswith('R_'):
        suffix = 'R_'
        suffix_target = 'L_'
    else:
        return

    parents = cmds.listRelatives(ctrl, parent=True)
    if not parents:
        return
        
    offset = parents[0]
    while offset and not offset.endswith('_offset'):
        parents = cmds.listRelatives(offset, parent=True)
        if not parents:
            return
        offset = parents[0]

    ctrl_mirror = ctrl.replace(suffix, suffix_target)
    offset_mirror = offset.replace(suffix, suffix_target)
    
    if cmds.objExists(ctrl_mirror) or cmds.objExists(offset_mirror):
        return

    offset_mirror = cmds.duplicate(offset, name=offset_mirror)[0]

    all_children = cmds.listRelatives(offset_mirror, allDescendents=True, fullPath=True) or []
    for child in all_children:
        short_name = child.split('|')[-1]
        new_name = short_name.replace(suffix, suffix_target)
        try:
            cmds.rename(child, new_name)
        except:
            pass

    try:
        sX = cmds.getAttr(offset + '.scaleX')
        tX = cmds.getAttr(offset + '.translateX')
        rY = cmds.getAttr(offset + '.rotateY')

        cmds.setAttr(offset_mirror + '.scaleX', -sX)
        cmds.setAttr(offset_mirror + '.translateX', -tX)
        cmds.setAttr(offset_mirror + '.rotateY', -rY)
    except:
        pass

    return offset_mirror, ctrl_mirror

# -------------------------------------------------------------------------------------------------
# ----------------------------------------- LIMIT ATTRIBUTE ---------------------------------------
# -------------------------------------------------------------------------------------------------
def add_lock_limit_attr(ctrl):
    if not cmds.objExists(ctrl):
        raise RuntimeError("{} n'existe pas".format(ctrl))

    if not cmds.attributeQuery("lockLimit", node=ctrl, exists=True):
        cmds.addAttr(
            ctrl,
            ln="lockLimit",
            at="bool",
            dv=1,
            k=True
        )

    limit_attrs = [
        # Translate
        "minTransXLimitEnable", "maxTransXLimitEnable",
        "minTransYLimitEnable", "maxTransYLimitEnable",
        "minTransZLimitEnable", "maxTransZLimitEnable",

        # Rotate
        "minRotXLimitEnable", "maxRotXLimitEnable",
        "minRotYLimitEnable", "maxRotYLimitEnable",
        "minRotZLimitEnable", "maxRotZLimitEnable",

        # Scale
        "minScaleXLimitEnable", "maxScaleXLimitEnable",
        "minScaleYLimitEnable", "maxScaleYLimitEnable",
        "minScaleZLimitEnable", "maxScaleZLimitEnable",
    ]

    for attr in limit_attrs:
        dst = "{}.{}".format(ctrl, attr)

        if cmds.objExists(dst):
            try:
                cmds.connectAttr(
                    "{}.lockLimit".format(ctrl),
                    dst,
                    force=True
                )
            except RuntimeError:
                pass

    return "{}.lockLimit".format(ctrl)

# -------------------------------------------------------------------------------------------------
# ---------------------------------------- NEG OFFSET CTRLS ---------------------------------------
# -------------------------------------------------------------------------------------------------
def create_neg_offset(ctrl, translate=True, rotate=False, scale=False):

    if not cmds.objExists(ctrl):
        cmds.error(f"{ctrl} n'existe pas")

    # BASE OFFSET
    parent = cmds.listRelatives(ctrl, parent=True)

    current_parent = parent[0] if parent else None

    top_offset = None
    last_offset = None



    # SCALE OFFSET 
    if scale:
        neg_scale_offset = f"{project_data['offset']['name']['negS']['prefix']}{ctrl}{project_data['offset']['name']['negS']['suffix']}"
        if not cmds.objExists(neg_scale_offset):
            neg_scale_offset = cmds.group(empty=True, name=neg_scale_offset)
            cmds.matchTransform(neg_scale_offset, ctrl)
            if current_parent:
                cmds.parent(neg_scale_offset, current_parent)

            reset_ctrl(neg_scale_offset)

            top_offset = neg_scale_offset
            last_offset = neg_scale_offset
            invert_md = cmds.createNode("multiplyDivide", name=f"{project_data['MD']['name']['classic']['prefix']}{ctrl}_invert{project_data['MD']['name']['classic']['suffix']}")
            scale_md = cmds.createNode("multiplyDivide", name=f"{project_data['MD']['name']['classic']['prefix']}{neg_scale_offset}{project_data['MD']['name']['classic']['suffix']}")
            cmds.setAttr(f"{invert_md}.operation", 2)

            for axis in "XYZ":
                cmds.connectAttr(f"{ctrl}.scale{axis}", f"{invert_md}.input2{axis}", force=True)
                cmds.setAttr(f"{invert_md}.input1{axis}", 1)
                cmds.connectAttr(f"{invert_md}.output{axis}", f"{scale_md}.input1{axis}", force=True)
                cmds.setAttr(f"{scale_md}.input2{axis}", 1)
                cmds.connectAttr(f"{scale_md}.output{axis}", f"{neg_scale_offset}.scale{axis}", force=True)

    # ROTATE OFFSET 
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
        neg_rotate_offset = f"{project_data['offset']['name']['negR']['prefix']}{ctrl}{project_data['offset']['name']['negR']['suffix']}"

        if not cmds.objExists(neg_rotate_offset):
            neg_rotate_offset = cmds.group(empty=True, name=neg_rotate_offset)
            cmds.matchTransform(neg_rotate_offset, ctrl)

            if last_offset:
                cmds.parent(neg_rotate_offset, last_offset)

            elif current_parent:
                cmds.parent(neg_rotate_offset, current_parent)

            reset_ctrl(neg_rotate_offset)

            cmds.setAttr(f"{neg_rotate_offset}.rotateOrder", neg_ro)

            if not top_offset:
                top_offset = neg_rotate_offset

            last_offset = neg_rotate_offset
            md_r = cmds.createNode("multiplyDivide", name=f"{project_data['MD']['name']['classic']['prefix']}{neg_rotate_offset}{project_data['MD']['name']['classic']['suffix']}")

            for axis in "XYZ":
                cmds.connectAttr(f"{ctrl}.rotate{axis}", f"{md_r}.input1{axis}", force=True)
                cmds.setAttr(f"{md_r}.input2{axis}", -1)
                cmds.connectAttr(f"{md_r}.output{axis}", f"{neg_rotate_offset}.rotate{axis}", force=True)

    # TRANSLATE OFFSET 

    if translate:
        neg_translate_offset = f"{project_data['offset']['name']['negT']['prefix']}{ctrl}{project_data['offset']['name']['negT']['suffix']}"

        if not cmds.objExists(neg_translate_offset):
            neg_translate_offset = cmds.group(empty=True, name=neg_translate_offset)
            cmds.matchTransform(neg_translate_offset, ctrl)

            if last_offset:
                cmds.parent(neg_translate_offset, last_offset)

            elif current_parent:
                cmds.parent(neg_translate_offset, current_parent)

            if not top_offset:
                top_offset = neg_translate_offset

            reset_ctrl(neg_translate_offset)

            cmds.parent(ctrl, neg_translate_offset)
            translate_md = cmds.createNode("multiplyDivide", name=f"{project_data['MD']['name']['classic']['prefix']}{neg_translate_offset}{project_data['MD']['name']['classic']['suffix']}")

            for axis in "XYZ":
                cmds.connectAttr(f"{ctrl}.translate{axis}", f"{translate_md}.input1{axis}", force=True)
                cmds.setAttr(f"{translate_md}.input2{axis}", -1)
                cmds.connectAttr(f"{translate_md}.output{axis}", f"{neg_translate_offset}.translate{axis}", force=True)

    return top_offset

# -------------------------------------------------------------------------------------------------
# ----------------------------------------- COMMANDES CTRLS ---------------------------------------
# -------------------------------------------------------------------------------------------------
def cmdCtrls(commande, 
             ctrl_prefix = project_data['ctrl']['name']['classic']['prefix'], 
             ctrl_suffix = project_data['ctrl']['name']['classic']['suffix']):
    
    selection = cmds.ls(sl=True)

    if selection:
        ctrls = [ctrl for ctrl in selection if ctrl.startswith(ctrl_prefix)]
        ctrls = [ctrl for ctrl in ctrls if ctrl.endswith(ctrl_suffix)]
    else:
        ctrls = cmds.ls(f"{ctrl_prefix}*{ctrl_suffix}") or []

    for ctrl in ctrls:
        commande(ctrl)