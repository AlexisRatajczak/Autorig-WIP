import maya.cmds as cmds
import re

# -------------------------------------------------------------------------------------------------
# ------------------------------------------ GET BCS NODE -----------------------------------------
# -------------------------------------------------------------------------------------------------
def get_bcs_node(mesh=None):

    if mesh is None:
        selection = cmds.ls(sl=True, long=True)
        if not selection:
            return None
        mesh = selection[0]

    history = cmds.listHistory(mesh) or []

    for node in history:
        if "bcs" in node.lower():
            return node

    return None

# -------------------------------------------------------------------------------------------------
# ---------------------------------------- GET BLENDSHAPE NODE ------------------------------------
# -------------------------------------------------------------------------------------------------
def get_blendshape_node(mesh=None):
    if mesh is None:
        selection = cmds.ls(sl=True, long=True)
        if not selection:
            return None
        mesh = selection[0]

    history = cmds.listHistory(mesh) or []

    blendshapes = cmds.ls(history, type="blendShape")

    return blendshapes[0] if blendshapes else None

# -------------------------------------------------------------------------------------------------
# --------------------------------------- CONNECT BLENDSHAPE --------------------------------------
# -------------------------------------------------------------------------------------------------
def connect_blendshape(bcs_node, 
                 ctrl_suffix = '_shape_ctrl', 
                 attr_to_channel={
                    "InOut": "translateX",
                    "LeftRight": "translateX",
                    "UpDn": "translateY",
                    "Open": "translateY",
                    "FwBw": "translateZ"
                    }):


    indices = cmds.getAttr(f"{bcs_node}.weight", multiIndices=True) or []

    for i in indices:

        attr_name = cmds.aliasAttr(f"{bcs_node}.weight[{i}]", q=True)

        if not attr_name:
            continue

        # -----------------------------------
        for key, channel in attr_to_channel.items():

            if key not in attr_name:
                continue

            match = re.match(rf"(.+?)_{key}([LR]?)$", attr_name)

            if not match:
                continue

            ctrl_name = match.group(1)

            if match.group(2) in ('L', 'R'):
                side = match.group(2)
            else:
                side = 'C'

            ctrl = f"{side}_{ctrl_name[0].lower() + ctrl_name[1:] + ctrl_suffix}"
            src_attr = f"{ctrl}.{channel}"
            dst_attr = f"{bcs_node}.weight[{i}]"
            # -----------------------------------
            if cmds.objExists(src_attr):
                try:
                    if not cmds.isConnected(src_attr, dst_attr):
                        cmds.connectAttr(src_attr, dst_attr, force=True)
                    print(f"CONNECTED : {src_attr} -> {dst_attr}")
                except Exception as e:
                    cmds.warning(str(e))

            else:
                cmds.warning(f"CTRL INTROUVABLE : {src_attr}")

