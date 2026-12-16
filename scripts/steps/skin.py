# POSTBUILD - Skin : poids par joint et par vertex de la version choisie dans la tab Build.

STEP = {
    "key": "skin",
    "label": "Skin",
    "description": "Importe les skinClusters (poids par joint et par vertex) de la version",
    "phase": "postbuild",
    "order": 30,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "skin")

    return cmds_data.import_files("skin", paths, context)
