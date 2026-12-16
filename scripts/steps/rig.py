# BUILD - Build Rig : PreBuild -> MainBuild -> PostBuild de chaque rig data du build (ceux de l'étape
# Guides, sinon celui choisi dans la tab).

STEP = {
    "key": "rig",
    "label": "Build Rig",
    "description": "PreBuild -> MainBuild -> PostBuild de chaque rig data",
    "phase": "build",
    "order": 10,
    "kind": "rig",
    "default": True,
}

from api import cmds_module


def run(context):
    if not rig_datas:
        raise ValueError("Choisis un rig data (ou lance l'étape Guides avant).")

    scene_rigs = cmds_module.list_rig_data()
    missing = [rig for rig in rig_datas if rig not in scene_rigs]

    if missing:
        raise ValueError(f"Rig data introuvable(s) : {', '.join(missing)}")

    for rig_data in rig_datas:
        cmds_module.build_rig(rig_data)

    return f"{len(rig_datas)} rig(s) buildé(s) : {', '.join(rig_datas)}"
