# IMPORT - Guides : un '<rig>.guides.json' par rig data. L'import remplit context["rig_datas"] : les étapes
# suivantes (checks, Build Rig, clean) travaillent sur ces rigs.

STEP = {
    "key": "guides",
    "label": "Guides",
    "description": "Importe les guides (un fichier par rig data) de la version",
    "phase": "import",
    "order": 30,
    "kind": "data",
    "default": True,
}

from api import cmds_data


def run(context):
    # files : fichiers cochés de la version (tab Build). Sans files (code copié) : la dernière version du dossier.
    paths = files or cmds_data.list_version_files(folder, "guides")

    return cmds_data.import_files("guides", paths, context)
