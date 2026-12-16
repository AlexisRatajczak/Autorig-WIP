# CLEAN - Delete Empty Groups : transforms sans enfant ni shape. Pas dans le layout par défaut.

STEP = {
    "key": "clean_empty_groups",
    "label": "Delete Empty Groups",
    "description": "Supprime les transforms sans enfant ni shape",
    "phase": "clean",
    "order": 50,
    "kind": "clean",
}

from api import cmds_data


def run(context):
    count = cmds_data.delete_empty_groups()

    return f"{count} groupe(s) supprimé(s)"
