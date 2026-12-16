# IMPORT - Structure : autres scènes Maya (.ma / .mb) de la version choisie dans la tab Build.

STEP = {
    "key": "structure",
    "label": "Structure",
    "description": "Importe les scènes de structure (.ma / .mb) de la version",
    "phase": "import",
    "order": 20,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "structure")

    return cmds_data.import_files("structure", paths, context)
