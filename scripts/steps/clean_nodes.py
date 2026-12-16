# CLEAN - Delete Nodes : nodes des noms / wildcards donnés (un par ligne). Peut être ajoutée plusieurs fois.

STEP = {
    "key": "clean_nodes",
    "label": "Delete Nodes",
    "description": "Supprime les nodes des noms / wildcards donnés",
    "phase": "clean",
    "order": 30,
    "kind": "clean",
    "default": True,
    "enabled": False,
    "unique": False,
    "options": [
        ("patterns", "lines", "Noms / wildcards (un par ligne)", ""),
    ],
}

from api import cmds_data


def run(context):
    patterns = [line.strip() for line in options["patterns"].replace(",", "\n").splitlines() if line.strip()]

    if not patterns:
        raise ValueError("Aucun nom / wildcard (bouton Options).")

    count = cmds_data.delete_nodes(patterns)

    return f"{count} node(s) supprimé(s)"
