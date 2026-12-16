import maya.cmds as cmds

# =========================================
# CHECK SINGLE VERTEX SELECTION
# =========================================
def check_single_vertex_selection(obj):
    # rien sélectionné
    if not obj:
        cmds.error("Aucun vertex sélectionné.")

    # plusieurs sélections
    if len(obj) != 1:
        cmds.error("Sélectionne un seul vertex.")

    # vérifie que c'est bien un vertex
    if ".vtx[" not in obj[0]:
        cmds.error("La sélection doit être un vertex.")

    return True

# =========================================
# CHECK FACE SELECTION
# =========================================
def check_face_selection(obj):

    if not obj:
        cmds.error("Aucune sélection.")

    for sel in obj:
        if ".f[" not in sel:
            cmds.error("La sélection doit contenir uniquement des faces.")

    return True

# =========================================
# remove POLYTWEAK
# =========================================
def remove_polyTweak(obj):
    history = cmds.listHistory(obj) or []
    tweaks = cmds.ls(history, type="polyTweak")

    if tweaks:
        cmds.delete(tweaks)
