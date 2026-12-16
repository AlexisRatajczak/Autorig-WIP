# CLEAN - Delete Guides : guides des rig data buildés ; avec l'option, aussi les modules et les rig data.

STEP = {
    "key": "clean_guides",
    "label": "Delete Guides",
    "description": "Supprime les guides des rig data buildés",
    "phase": "clean",
    "order": 10,
    "kind": "clean",
    "default": True,
    "enabled": False,
    "options": [
        ("with_data", "bool", "Aussi les modules et rig data (network)", False),
    ],
}

from api import cmds_data


def run(context):
    count = cmds_data.delete_guides(rig_datas or None, with_data=options["with_data"])

    return f"{count} node(s) supprimé(s)"
