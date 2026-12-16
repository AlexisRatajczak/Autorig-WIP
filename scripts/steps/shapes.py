# POSTBUILD - Ctrl Shapes : shapes, couleurs et épaisseur des ctrls de la version choisie dans la tab Build.

STEP = {
    "key": "shapes",
    "label": "Ctrl Shapes",
    "description": "Importe les shapes / couleurs / épaisseurs des ctrls de la version",
    "phase": "postbuild",
    "order": 10,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "shapes")

    return cmds_data.import_files("shapes", paths, context)
