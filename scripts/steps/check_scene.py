# PREBUILD - Check Scene : nodes / plugins inconnus, namespaces, références non chargées, layers.
# Problèmes : warning (le build continue), ou erreur avec l'option 'Bloquant'.

STEP = {
    "key": "check_scene",
    "label": "Check Scene",
    "description": "Nodes / plugins inconnus, namespaces, références non chargées, layers",
    "phase": "prebuild",
    "order": 30,
    "kind": "check",
    "default": True,
    "options": [
        ("strict", "bool", "Bloquant : erreur si problème (sinon warning)", False),
    ],
}

from api import cmds_data


def run(context):
    issues = cmds_data.check_scene()

    return cmds_data.check_result(issues, strict=options["strict"])
