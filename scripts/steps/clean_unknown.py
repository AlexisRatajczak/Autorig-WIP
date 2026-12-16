# CLEAN - Delete Unknown : nodes et plugins inconnus.

STEP = {
    "key": "clean_unknown",
    "label": "Delete Unknown",
    "description": "Supprime les nodes et plugins inconnus",
    "phase": "clean",
    "order": 20,
    "kind": "clean",
    "default": True,
    "enabled": False,
}

from api import cmds_data


def run(context):
    count = cmds_data.delete_unknown()

    return f"{count} node(s) / plugin(s) supprimé(s)"
