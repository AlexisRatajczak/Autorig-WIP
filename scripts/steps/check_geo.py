# PREBUILD - Check Geo : checks du Modeling Checker (mêmes settings) sur toute la scène, catégories au choix.
# Problèmes : warning (le build continue), ou erreur avec l'option 'Bloquant'.

STEP = {
    "key": "check_geo",
    "label": "Check Geo",
    "description": "Checks du Modeling Checker (mêmes settings) sur toute la scène",
    "phase": "prebuild",
    "order": 20,
    "kind": "check",
    "default": True,
    "options": [
        ("categories", "choices", "Catégories", ["Mesh", "UV"], ["Naming", "Mesh", "UV", "Material", "Color"]),
        ("strict", "bool", "Bloquant : erreur si problème (sinon warning)", False),
    ],
}

from api import cmds_data


def run(context):
    issues = cmds_data.check_geo(options["categories"] or None)

    return cmds_data.check_result(issues, strict=options["strict"])
