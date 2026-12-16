from . import cmdsCtrl, cmdsBS
import maya.cmds as cmds
from importlib import reload
reload(cmdsCtrl)

#LOAD DATA
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "rig_config.json"

with open(CONFIG, "r") as f:
    project_data = json.load(f)

# -------------------------------------------------------------------------------------------------
def limitCtrls():
    print('LIMIT CTRLS')
    cmdsCtrl.cmdCtrls(cmdsCtrl.add_lock_limit_attr, ctrl_prefix = project_data['ctrl']['name']['shape']['prefix'], ctrl_suffix = project_data['ctrl']['name']['shape']['suffix'])

def resetCtrls():
    print('RESET CTRLS')
    cmdsCtrl.cmdCtrls(cmdsCtrl.reset_ctrl)

def mirrorCtrls():
    print('MIRROR CTRLS')
    cmdsCtrl.cmdCtrls(cmdsCtrl.mirror_ctrl, ctrl_prefix = project_data['ctrl']['name']['shape']['prefix'], ctrl_suffix = project_data['ctrl']['name']['shape']['suffix'])

def negOffsetCtrls():
    print('NEG OFFSET CTRLS')
    cmdsCtrl.cmdCtrls(cmdsCtrl.create_neg_offset, ctrl_prefix = project_data['ctrl']['name']['shape']['prefix'], ctrl_suffix = project_data['ctrl']['name']['shape']['suffix'])


def connectBS():
    print('LINK BLENDSHAPES')
    selection = cmds.ls(sl=True)
    for obj in selection:
        bcs_node = cmdsBS.get_bcs_node(obj)
        cmdsBS.connect_blendshape(bcs_node)