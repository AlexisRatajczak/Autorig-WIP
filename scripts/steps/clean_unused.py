# CLEAN - Delete Unused Nodes : Hypershade 'Delete Unused Nodes'. Pas dans le layout par défaut.

STEP = {
    "key": "clean_unused",
    "label": "Delete Unused Nodes",
    "description": "Hypershade : Delete Unused Nodes",
    "phase": "clean",
    "order": 40,
    "kind": "clean",
}

from api import cmds_data


def run(context):
    count = cmds_data.delete_unused()

    return f"{count} node(s) supprimé(s)"
