# ====================================================================================================================
# API
# ====================================================================================================================
#
#   Façade sur les utilities et les modules d'autorig, séparée par domaine :
#
#       rig             - joints, ctrls, contraintes de matrix, space switch, ruban
#       module          - modules d'autorig (guides) : création, scène, rig data, guides, build
#       module_settings - dict complet des settings de chaque module (généré depuis les attributes.json)
#       shapes          - librairie de shapes de ctrls, couleur / épaisseur, copie, miroir, transform des CVs
#       skin            - bind, transfer, scan, import / export des poids, Skin Tools (Maya 2027)
#       blendshape      - blendShape, targets, inbetweens, groupes, templates, import / export
#       rbf             - nodes RBF (fpRbfSolver), import / export
#       data            - fichiers de données par type, dossier de build versionné, build complet
#       geo             - requêtes scène, checks / fixes mesh, UV, matières, couleurs, naming
#       scene           - sélection, undo, nodes, version de Maya
#       settings        - fichiers de settings des outils
#
#       from api import module, shapes, skin, data
#
#       module.create_rig_data("Dragon")
#       arm = module.create_arm(side="Left", rig_data="Dragon")
#       shapes.replace_shape("L_hand_ctrl", "gear")
#       data.build("D:/chars/dragon")
#
#   Les fonctions de rig, module, shapes, skin, blendshape, rbf, geo et settings sont aussi accessibles à plat :
#
#       import api
#       api.create_ctrl("L_arm_00_ctrl", shape="circle")
#
#   scene, data et module_settings restent dans leur namespace (api.scene.select, api.data.build...).
#
# ====================================================================================================================

from . import cmds_rig
from . import cmds_module
from . import cmds_module_settings
from . import cmds_shapes
from . import cmds_skin
from . import cmds_blendshape
from . import cmds_rbf
from . import cmds_data
from . import cmds_geo
from . import cmds_scene
from . import cmds_settings

from importlib import reload

reload(cmds_rig)
reload(cmds_module)
reload(cmds_module_settings)
reload(cmds_shapes)
reload(cmds_skin)
reload(cmds_blendshape)
reload(cmds_rbf)
reload(cmds_data)
reload(cmds_geo)
reload(cmds_scene)
reload(cmds_settings)

from .cmds_rig import *
from .cmds_module import *
from .cmds_shapes import *
from .cmds_skin import *
from .cmds_blendshape import *
from .cmds_rbf import *
from .cmds_geo import *
from .cmds_settings import *
