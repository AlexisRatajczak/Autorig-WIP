# PREBUILD - Check Guides : rig data, modules, moduleType, attributs, root guide / guides, noms en double,
# parents. Problèmes : warning (le build continue), ou erreur avec l'option 'Bloquant'.

STEP = {
    "key": "check_guides",
    "label": "Check Guides",
    "description": "Rig data, modules, moduleType, attributs, root guide / guides, noms en double, parents",
    "phase": "prebuild",
    "order": 10,
    "kind": "check",
    "default": True,
    "options": [
        ("strict", "bool", "Bloquant : erreur si problème (sinon warning)", False),
    ],
}

from api import cmds_data


def run(context):
    # rig_datas : ceux de l'étape Guides (sinon celui de la tab). Aucun : tous les rig data de la scène.
    issues = cmds_data.check_guides(rig_datas or None)

    return cmds_data.check_result(issues, strict=options["strict"])
