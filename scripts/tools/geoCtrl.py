import maya.cmds as cmds
from tools.utilities import geo_utilities, ctrl_utilities

from importlib import reload
reload(geo_utilities)
reload(ctrl_utilities)

suffix_ctrl = "_ctrl"
suffix_offset = "_offset"
suffix_neg_offset = "_neg_offset"

def createGeoCtrl(name, faces, vertex):

    msh = faces[0].split('.')[0]

    for s in faces:
        if not s.startswith(msh):
            cmds.error()
            
    ctrl = cmds.duplicate(msh, n= name + suffix_ctrl)[0]
    ctrlShape = cmds.listRelatives(ctrl, s=True)[0]
    mshShape = cmds.listRelatives(msh, s=True)[0]

    cmds.connectAttr(mshShape+".outMesh", ctrlShape+".inMesh")

    ctrl_faces = []
    for face in faces:
        ctrl_faces.append(face.replace(msh, ctrl))
        
    cmds.select(clear=True)
    cmds.select(ctrl+".f[*]", r=True)
    cmds.select(ctrl_faces , d=True)
    cmds.delete()

    geo_utilities.remove_polyTweak(ctrl)

    offset = cmds.group(n=f'{name}_offset', em=True, w=True)

    pos = cmds.pointPosition(vertex, world=True)
    cmds.xform(offset, worldSpace=True, translation=pos)
    cmds.xform(ctrl, piv=pos, ws=True)
    cmds.parent(ctrl, offset)
    cmds.makeIdentity(ctrl, apply=True, translate=True, rotate=True, scale=True, normal=False)

    ctrl_utilities.create_neg_offset(ctrl, translate = True, rotate = True, scale = True)


    ##########################################################

    shape = cmds.listRelatives(msh, shapes=True)[0]

    # CONVERT VERTEX -> UV
    uv = cmds.polyListComponentConversion(vertex, toUV=True)
    uv = cmds.ls(uv, flatten=True)[0]

    # GET UV VALUES
    u, v = cmds.polyEditUV(uv, query=True)

    # CREATE NODE
    uvpin = cmds.createNode("uvPin", name=f"{name}_uvpin")
    multMtx = cmds.createNode("multMatrix", name=f"{name}_multMtx")
    decomposeMtx = cmds.createNode("decomposeMatrix", name=f"{name}_decomposeMtx")

    # SET UV
    cmds.setAttr(f"{uvpin}.coordinate[0].coordinateU", u)
    cmds.setAttr(f"{uvpin}.coordinate[0].coordinateV", v)

    # CONNECT 
    cmds.connectAttr(f"{shape}.worldMesh[0]", f"{uvpin}.deformedGeometry",force=True)
    cmds.connectAttr(f"{uvpin}.outputMatrix[0]", f"{multMtx}.matrixIn[0]", force=True)
    cmds.connectAttr(f"{offset}.worldInverseMatrix[0]", f"{multMtx}.matrixIn[1]", force=True)
    cmds.connectAttr(f"{multMtx}.matrixSum", f"{decomposeMtx}.inputMatrix", force=True)
    cmds.connectAttr(f"{decomposeMtx}.outputTranslate", f"{ctrl}.rotatePivot", force=True)

