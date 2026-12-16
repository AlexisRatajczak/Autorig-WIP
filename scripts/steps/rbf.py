# POSTBUILD - RBF : nodes RBF de la version choisie dans la tab Build.

STEP = {
    "key": "rbf",
    "label": "RBF",
    "description": "Importe les nodes RBF de la version",
    "phase": "postbuild",
    "order": 40,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "rbf")

    return cmds_data.import_files("rbf", paths, context)
