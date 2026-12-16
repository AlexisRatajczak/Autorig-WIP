# IMPORT - Modeling : scènes de modeling (.ma / .mb) de la version choisie dans la tab Build.

STEP = {
    "key": "modeling",
    "label": "Modeling",
    "description": "Importe les scènes de modeling (.ma / .mb) de la version",
    "phase": "import",
    "order": 10,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "modeling")

    return cmds_data.import_files("modeling", paths, context)
