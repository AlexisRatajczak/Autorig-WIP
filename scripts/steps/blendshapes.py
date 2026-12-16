# POSTBUILD - Blendshapes : blendShapes et targets de la version choisie dans la tab Build, et leurs connexions
# (attributs des ctrls, directes ou via leurs condition nodes positif / négatif) si l'option est cochée.

STEP = {
    "key": "blendshapes",
    "label": "Blendshapes",
    "description": "Importe les blendShapes, leurs targets et leurs connexions de la version",
    "phase": "postbuild",
    "order": 20,
    "kind": "data",
    "default": True,
    "options": [
        ("connections", "bool", "Connexions : ctrls -> poids (et condition nodes)", True),
    ],
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "blendshapes")

    return cmds_data.import_files("blendshapes", paths, context, connections=options.get("connections", True))
