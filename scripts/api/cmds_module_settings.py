# ====================================================================================================================
# API - MODULE SETTINGS
# ====================================================================================================================
#
#   Dict 'settings' / 'attributes' complet de chaque module de l'autorig, avec les valeurs par défaut de son
#   attributes.json (enums par nom, vecteurs en tuple, messages : node / liste de nodes). baseName / side / index
#   / moduleType se passent en argument des fonctions create_* / build_* de api.module.
#
#       from api import module, module_settings
#
#       settings = dict(module_settings.ARM_SETTINGS, stretchIk=1, useRibbon=1)
#       module.build_arm(joints="L_shoulder_jnt", attributes=settings, side="L")
#
#   Valeurs toujours à jour, lues sur le module : api.module.get_default_settings(module_type).
#
#   FICHIER GÉNÉRÉ depuis core/autorig/modules/*/attributes.json : à régénérer quand ils changent.
#
# ====================================================================================================================

__all__ = [
    "JNT_SETTINGS",
    "CTRL_SETTINGS",
    "SIMPLE_FK_SETTINGS",
    "SIMPLE_IK_SETTINGS",
    "SPINE_SETTINGS",
    "RIBBON_SETTINGS",
    "LIMB_SETTINGS",
    "ARM_SETTINGS",
    "LEG_BIPED_SETTINGS",
    "LEG_QUADRUPED_SETTINGS",
    "CLAVICLE_SETTINGS",
    "FINGER_SETTINGS",
    "FOOT_SETTINGS",
    "METACARPAL_SETTINGS",
    "SPINE_RIBBON_SETTINGS",
    "BASE_SETTINGS",
    "SETTINGS",
]

# ==========================================================
# Simple_Jnt - create_jnt / build_jnt
#   Chaîne de joints simple (un ctrl par joint)
# ==========================================================

JNT_SETTINGS = {
    # Build
    'constraintType':         'Matrix',                  # Matrix | Classic
    'simpleConnection':       0,
    'offsetGroup':            0,
    'noCtrl':                 0,
    'attributesHost':         None,                      # node(s)
    'mirrorOrientationX':     0,
    'mirrorOrientationY':     0,
    'mirrorOrientationZ':     0,

    # Shape
    'shapeCtrl':              'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':         (0.0, 0.0, 0.0),
    'shapeRotate':            (0.0, 0.0, 0.0),
    'shapeScale':             1.0,

    # Orientation
    'jointOrientation':       'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':              (1.0, 0.0, 0.0),
    'upVector':               (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Simple_Ctrl - create_ctrl_module / build_ctrl_module
#   Un ctrl seul (root guide), sans joint
# ==========================================================

CTRL_SETTINGS = {
    # Build
    'offsetGroup':            0,
    'mirrorOrientationX':     0,
    'mirrorOrientationY':     0,
    'mirrorOrientationZ':     0,

    # Shape
    'shapeCtrl':              'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':         (0.0, 0.0, 0.0),
    'shapeRotate':            (0.0, 0.0, 0.0),
    'shapeScale':             1.0,

    # Space Switch
    'spaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Simple_Fk - create_simple_fk / build_simple_fk
#   Chaîne FK
# ==========================================================

SIMPLE_FK_SETTINGS = {
    # Build
    'constraintType':         'Matrix',                  # Matrix | Classic
    'simpleConnection':       0,
    'offsetGroup':            0,
    'noCtrl':                 0,
    'attributesHost':         None,                      # node(s)
    'mirrorOrientationX':     0,
    'mirrorOrientationY':     0,
    'mirrorOrientationZ':     0,

    # FK
    'lastCtrl':               0,
    'subCtrl':                0,
    'subCtrlSize':            0.75,

    # Shape
    'shapeCtrl':              'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':         (0.0, 0.0, 0.0),
    'shapeRotate':            (0.0, 0.0, 0.0),
    'shapeScale':             1.0,

    # Orientation
    'jointOrientation':       'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':              (1.0, 0.0, 0.0),
    'upVector':               (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Simple_Ik - create_simple_ik / build_simple_ik
#   Chaîne IK (pole vector, stretch)
# ==========================================================

SIMPLE_IK_SETTINGS = {
    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'noCtrl':                     0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # IK
    'rotatePlaneSolver':          1,
    'stretchIk':                  1,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleCtrlOrient':             'World',                   # World | Joint

    # Shape
    'shapeCtrl':                  'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Simple_Spine - create_spine / build_spine
#   Spline IK (bassin -> poitrine)
# ==========================================================

SPINE_SETTINGS = {
    # Build
    'constraintType':         'Matrix',                  # Matrix | Classic
    'simpleConnection':       0,
    'offsetGroup':            0,
    'attributesHost':         None,                      # node(s)
    'mirrorOrientationX':     0,
    'mirrorOrientationY':     0,
    'mirrorOrientationZ':     0,

    # Spine
    'spineJointCount':        5,
    'twistMethod':            'Advanced Twist',          # Advanced Twist | Up Curve
    'upCurveOffset':          2.0,
    'mainShape':              'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'mainSize':               1.5,
    'subShape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'subSize':                1.0,

    # Shape
    'shapeTranslate':         (0.0, 0.0, 0.0),
    'shapeRotate':            (0.0, 0.0, 0.0),
    'shapeScale':             1.0,

    # Orientation
    'jointOrientation':       'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':              (1.0, 0.0, 0.0),
    'upVector':               (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Simple_Ribbon - create_ribbon_module / build_ribbon
#   Ruban NURBS
# ==========================================================

RIBBON_SETTINGS = {
    # Build
    'constraintType':            'Matrix',                  # Matrix | Classic
    'simpleConnection':          0,
    'offsetGroup':               0,
    'noCtrl':                    0,
    'attributesHost':            None,                      # node(s)
    'mirrorOrientationX':        0,
    'mirrorOrientationY':        0,
    'mirrorOrientationZ':        0,

    # Orientation
    'jointOrientation':          'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                 (1.0, 0.0, 0.0),
    'upVector':                  (0.0, 0.0, 1.0),

    # Ribbon
    'bindJointCount':            9,
    'ribbonWidth':               2.0,
    'ribbonSurface':             None,                      # node(s)
    'ribbonJointGuides':         [],                        # node(s)
    'ribbonDirection':           'U',                       # Auto | U | V
    'ribbonOffsetDirection':     'Z',                       # Y | Z
    'ribbonReverse':             0,
    'ribbonPinch':               0.01,
    'ribbonDegree':              '2',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':     0,
    'follicleScale':             1,
    'ribbonStretch':             0,
    'levelCount':                1,

    # Level 1
    'level1ControlCount':        3,
    'level1Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':      (0.0, 0.0, 0.0),
    'level1ShapeScale':          (1.0, 1.0, 1.0),

    # Level 2
    'level2ControlCount':        3,
    'level2Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':      (0.0, 0.0, 0.0),
    'level2ShapeScale':          (1.0, 1.0, 1.0),

    # Level 3
    'level3ControlCount':        3,
    'level3Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level3ShapeTranslate':      (0.0, 0.0, 0.0),
    'level3ShapeScale':          (1.0, 1.0, 1.0),

    # Level 4
    'level4ControlCount':        3,
    'level4Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level4ShapeTranslate':      (0.0, 0.0, 0.0),
    'level4ShapeScale':          (1.0, 1.0, 1.0),

    # Level 5
    'level5ControlCount':        3,
    'level5Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level5ShapeTranslate':      (0.0, 0.0, 0.0),
    'level5ShapeScale':          (1.0, 1.0, 1.0),
}

# ==========================================================
# Limb - create_limb / build_limb
#   Membre IK/FK (3 joints), stretch, ruban optionnel
# ==========================================================

LIMB_SETTINGS = {
    # General
    'guide0Name':                 'upper',
    'guide1Name':                 'middle',
    'guide2Name':                 'end',

    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # Shape
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # IK/FK Switch
    'ikFkDefault':                'FK',                      # FK | IK

    # FK
    'lastCtrl':                   1,
    'subCtrl':                    0,
    'subCtrlSize':                0.75,
    'fkShape':                    'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'fkSize':                     1.0,

    # IK
    'ikShape':                    'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'ikSize':                     1.0,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleShape':                  'diamond',                 # diamond | circle | square | cube | sphere | arrow | plus | pyramid
    'poleCtrlOrient':             'World',                   # World | Joint
    'poleSize':                   1.0,
    'poleDistance':               1.0,
    'stretchIk':                  1,

    # Ribbon
    'useRibbon':                  0,
    'bindJointCount':             5,
    'ribbonWidth':                2.0,
    'ribbonDirection':            'U',                       # Auto | U | V
    'ribbonOffsetDirection':      'Z',                       # Y | Z
    'ribbonReverse':              0,
    'ribbonPinch':                0.1,
    'ribbonDegree':               '1',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':      0,
    'follicleScale':              1,
    'levelCount':                 1,
    'level1ControlCount':         5,
    'level1Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':       (0.0, 0.0, 0.0),
    'level1ShapeScale':           (1.0, 1.0, 1.0),
    'level2ControlCount':         3,
    'level2Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':       (0.0, 0.0, 0.0),
    'level2ShapeScale':           (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_Arm - create_arm / build_arm
#   Bras : épaule, coude, poignet
# ==========================================================

ARM_SETTINGS = {
    # General
    'guide0Name':                 'shoulder',
    'guide1Name':                 'elbow',
    'guide2Name':                 'wrist',

    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # Shape
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # IK/FK Switch
    'ikFkDefault':                'FK',                      # FK | IK

    # FK
    'lastCtrl':                   1,
    'subCtrl':                    0,
    'subCtrlSize':                0.75,
    'fkShape':                    'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'fkSize':                     1.0,

    # IK
    'ikShape':                    'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'ikSize':                     1.0,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleShape':                  'diamond',                 # diamond | circle | square | cube | sphere | arrow | plus | pyramid
    'poleCtrlOrient':             'World',                   # World | Joint
    'poleSize':                   1.0,
    'poleDistance':               1.0,
    'stretchIk':                  1,

    # Ribbon
    'useRibbon':                  0,
    'bindJointCount':             5,
    'ribbonWidth':                2.0,
    'ribbonDirection':            'U',                       # Auto | U | V
    'ribbonOffsetDirection':      'Z',                       # Y | Z
    'ribbonReverse':              0,
    'ribbonPinch':                0.1,
    'ribbonDegree':               '1',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':      0,
    'follicleScale':              1,
    'levelCount':                 1,
    'level1ControlCount':         5,
    'level1Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':       (0.0, 0.0, 0.0),
    'level1ShapeScale':           (1.0, 1.0, 1.0),
    'level2ControlCount':         3,
    'level2Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':       (0.0, 0.0, 0.0),
    'level2ShapeScale':           (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_LegBiped - create_leg_biped / build_leg_biped
#   Jambe bipède : hanche, genou, cheville
# ==========================================================

LEG_BIPED_SETTINGS = {
    # General
    'guide0Name':                 'hip',
    'guide1Name':                 'knee',
    'guide2Name':                 'ankle',

    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # Shape
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # IK/FK Switch
    'ikFkDefault':                'FK',                      # FK | IK

    # FK
    'lastCtrl':                   1,
    'subCtrl':                    0,
    'subCtrlSize':                0.75,
    'fkShape':                    'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'fkSize':                     1.0,

    # IK
    'ikShape':                    'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'ikSize':                     1.0,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleShape':                  'diamond',                 # diamond | circle | square | cube | sphere | arrow | plus | pyramid
    'poleCtrlOrient':             'World',                   # World | Joint
    'poleSize':                   1.0,
    'poleDistance':               1.0,
    'stretchIk':                  1,

    # Ribbon
    'useRibbon':                  0,
    'bindJointCount':             5,
    'ribbonWidth':                2.0,
    'ribbonDirection':            'U',                       # Auto | U | V
    'ribbonOffsetDirection':      'Z',                       # Y | Z
    'ribbonReverse':              0,
    'ribbonPinch':                0.1,
    'ribbonDegree':               '1',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':      0,
    'follicleScale':              1,
    'levelCount':                 1,
    'level1ControlCount':         5,
    'level1Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':       (0.0, 0.0, 0.0),
    'level1ShapeScale':           (1.0, 1.0, 1.0),
    'level2ControlCount':         3,
    'level2Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':       (0.0, 0.0, 0.0),
    'level2ShapeScale':           (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_LegQuadruped - create_leg_quadruped / build_leg_quadruped
#   Jambe quadrupède : hanche, genou, jarret, pied
# ==========================================================

LEG_QUADRUPED_SETTINGS = {
    # General
    'guide0Name':                 'hip',
    'guide1Name':                 'knee',
    'guide2Name':                 'hock',
    'guide3Name':                 'foot',

    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # Shape
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # IK/FK Switch
    'ikFkDefault':                'FK',                      # FK | IK

    # FK
    'lastCtrl':                   1,
    'subCtrl':                    0,
    'subCtrlSize':                0.75,
    'fkShape':                    'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'fkSize':                     1.0,

    # IK
    'ikShape':                    'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'ikSize':                     1.0,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleShape':                  'diamond',                 # diamond | circle | square | cube | sphere | arrow | plus | pyramid
    'poleCtrlOrient':             'World',                   # World | Joint
    'quadrupedIkMethod':          'RP_RP',                   # SC_RP | RP_RP | RP_SC
    'poleSize':                   1.0,
    'secondaryShape':             'sphere',                  # sphere | circle | square | cube | diamond | arrow | plus | pyramid
    'secondarySize':              0.75,
    'poleDistance':               1.0,
    'stretchIk':                  1,

    # Ribbon
    'useRibbon':                  0,
    'bindJointCount':             5,
    'ribbonWidth':                2.0,
    'ribbonDirection':            'U',                       # Auto | U | V
    'ribbonOffsetDirection':      'Z',                       # Y | Z
    'ribbonReverse':              0,
    'ribbonPinch':                0.1,
    'ribbonDegree':               '1',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':      0,
    'follicleScale':              1,
    'levelCount':                 1,
    'level1ControlCount':         5,
    'level1Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':       (0.0, 0.0, 0.0),
    'level1ShapeScale':           (1.0, 1.0, 1.0),
    'level2ControlCount':         3,
    'level2Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':       (0.0, 0.0, 0.0),
    'level2ShapeScale':           (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_Clavicle - create_clavicle / build_clavicle
#   Clavicule (IK 2 joints)
# ==========================================================

CLAVICLE_SETTINGS = {
    # General
    'guide0Name':               'clavicle',
    'guide1Name':               'clavicleEnd',

    # Build
    'constraintType':           'Matrix',                  # Matrix | Classic
    'simpleConnection':         0,
    'offsetGroup':              0,
    'noCtrl':                   0,
    'attributesHost':           None,                      # node(s)
    'mirrorOrientationX':       0,
    'mirrorOrientationY':       0,
    'mirrorOrientationZ':       0,

    # IK
    'stretchIk':                0,
    'ikCtrlOrient':             'Joint',                   # Joint | World

    # Shape
    'shapeCtrl':                'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':           (0.0, 0.0, 0.0),
    'shapeRotate':              (0.0, 0.0, 0.0),
    'shapeScale':               1.0,

    # Orientation
    'jointOrientation':         'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                (1.0, 0.0, 0.0),
    'upVector':                 (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':       [],                        # node(s)
    'ikSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_Finger - create_finger / build_finger
#   Doigt (4 à 5 joints)
# ==========================================================

FINGER_SETTINGS = {
    # General
    'guide0Name':                 'base',
    'guide1Name':                 'middle',
    'guide2Name':                 'distal',
    'guide3Name':                 'tip',
    'guide4Name':                 '',

    # Build
    'constraintType':             'Matrix',                  # Matrix | Classic
    'simpleConnection':           0,
    'offsetGroup':                0,
    'attributesHost':             None,                      # node(s)
    'mirrorOrientationX':         0,
    'mirrorOrientationY':         0,
    'mirrorOrientationZ':         0,

    # Shape
    'shapeTranslate':             (0.0, 0.0, 0.0),
    'shapeRotate':                (0.0, 0.0, 0.0),
    'shapeScale':                 1.0,

    # Orientation
    'jointOrientation':           'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                  (1.0, 0.0, 0.0),
    'upVector':                   (0.0, 0.0, 1.0),

    # Finger
    'invertCurl':                 0,
    'spreadFactor':               1.0,

    # IK/FK Switch
    'ikFkDefault':                'FK',                      # FK | IK

    # FK
    'lastCtrl':                   0,
    'subCtrl':                    0,
    'subCtrlSize':                0.75,
    'fkShape':                    'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'fkSize':                     0.5,

    # IK
    'ikShape':                    'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'ikSize':                     0.5,
    'ikCtrlOrient':               'Joint',                   # Joint | World
    'poleShape':                  'diamond',                 # diamond | circle | square | cube | sphere | arrow | plus | pyramid
    'poleCtrlOrient':             'World',                   # World | Joint
    'poleSize':                   0.3,
    'poleDistance':               1.0,
    'stretchIk':                  1,

    # Ribbon
    'useRibbon':                  0,
    'bindJointCount':             5,
    'ribbonWidth':                2.0,
    'ribbonDirection':            'U',                       # Auto | U | V
    'ribbonOffsetDirection':      'Z',                       # Y | Z
    'ribbonReverse':              0,
    'ribbonPinch':                0.1,
    'ribbonDegree':               '1',                       # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':      0,
    'follicleScale':              1,
    'levelCount':                 1,
    'level1ControlCount':         5,
    'level1Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':       (0.0, 0.0, 0.0),
    'level1ShapeScale':           (1.0, 1.0, 1.0),
    'level2ControlCount':         3,
    'level2Shape':                'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':       (0.0, 0.0, 0.0),
    'level2ShapeScale':           (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':         [],                        # node(s)
    'ikSpaceSwitchTargets':       [],                        # node(s)
    'poleSpaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_Foot - create_foot / build_foot
#   Pied (cheville -> orteils, pivots heel / tiptoe / bank)
# ==========================================================

FOOT_SETTINGS = {
    # Build
    'constraintType':         'Matrix',                  # Matrix | Classic
    'offsetGroup':            0,
    'attributesHost':         None,                      # node(s)
    'mirrorOrientationX':     0,
    'mirrorOrientationY':     0,
    'mirrorOrientationZ':     0,

    # Foot
    'attachToLeg':            1,
    'footShape':              'cube',                    # cube | circle | square | sphere | diamond | arrow | plus | pyramid
    'footSize':               1.0,
    'pivotControls':          1,
    'pivotCtrlSize':          1.0,
    'rollFactor':             10.0,
    'ballAngle':              30.0,
    'rollCtrlOffset':         2.0,
    'phalanxAngle':           20.0,
    'fkCtrlSize':             1.0,

    # Shape
    'shapeTranslate':         (0.0, 0.0, 0.0),
    'shapeRotate':            (0.0, 0.0, 0.0),
    'shapeScale':             1.0,

    # Orientation
    'jointOrientation':       'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':              (1.0, 0.0, 0.0),
    'upVector':               (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':     [],                        # node(s)
}

# ==========================================================
# Limb_Metacarpal - create_metacarpal / build_metacarpal
#   Métacarpe (IK 2 joints sous un ctrl FK, comme la clavicule)
# ==========================================================

METACARPAL_SETTINGS = {
    # General
    'guide0Name':                'metacarpal',
    'guide1Name':                'knuckle',

    # Build
    'constraintType':            'Matrix',                  # Matrix | Classic
    'simpleConnection':          0,
    'offsetGroup':               0,
    'noCtrl':                    0,
    'attributesHost':            None,                      # node(s)
    'mirrorOrientationX':        0,
    'mirrorOrientationY':        0,
    'mirrorOrientationZ':        0,

    # IK
    'stretchIk':                 0,
    'ikCtrlOrient':              'Joint',                   # Joint | World

    # Shape
    'shapeCtrl':                 'Default',                 # Default | circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'shapeTranslate':            (0.0, 0.0, 0.0),
    'shapeRotate':               (0.0, 0.0, 0.0),
    'shapeScale':                0.5,

    # Orientation
    'jointOrientation':          'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                 (1.0, 0.0, 0.0),
    'upVector':                  (0.0, 0.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':        [],                        # node(s)
    'ikSpaceSwitchTargets':      [],                        # node(s)
}

# ==========================================================
# Limb_SpineRibbon - create_spine_ribbon / build_spine_ribbon
#   Colonne en ruban (5 guides ou plus)
# ==========================================================

SPINE_RIBBON_SETTINGS = {
    # Build
    'constraintType':            'Matrix',                  # Matrix | Classic
    'simpleConnection':          0,
    'offsetGroup':               0,
    'attributesHost':            None,                      # node(s)
    'mirrorOrientationX':        0,
    'mirrorOrientationY':        0,
    'mirrorOrientationZ':        0,

    # Shape
    'shapeTranslate':            (0.0, 0.0, 0.0),
    'shapeRotate':               (0.0, 0.0, 0.0),
    'shapeScale':                1.0,

    # Orientation
    'jointOrientation':          'Chain Plane',             # Chain Plane | Guide Up | Guides
    'aimVector':                 (1.0, 0.0, 0.0),
    'upVector':                  (0.0, 0.0, 1.0),

    # FK
    'fkShape':                   'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'lastCtrl':                  1,
    'subCtrl':                   0,
    'subCtrlSize':               0.75,
    'fkSize':                    1.5,

    # Ribbon
    'bindJointCount':            9,
    'ribbonWidth':               2.0,
    'ribbonDirection':           'U',                       # Auto | U | V
    'ribbonPinch':               0.01,
    'ribbonDegree':              'Auto',                    # Auto | 1 | 2 | 3 | 5 | 7
    'ribbonUniformIsoparms':     0,
    'follicleScale':             1,
    'ribbonStretch':             0,
    'levelCount':                1,

    # Level 1
    'level1ControlCount':        5,
    'level1Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level1ShapeTranslate':      (0.0, 0.0, 0.0),
    'level1ShapeScale':          (1.0, 1.0, 1.0),

    # Level 2
    'level2ControlCount':        3,
    'level2Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level2ShapeTranslate':      (0.0, 0.0, 0.0),
    'level2ShapeScale':          (1.0, 1.0, 1.0),

    # Level 3
    'level3ControlCount':        3,
    'level3Shape':               'circle',                  # circle | square | cube | sphere | diamond | arrow | plus | pyramid
    'level3ShapeTranslate':      (0.0, 0.0, 0.0),
    'level3ShapeScale':          (1.0, 1.0, 1.0),

    # Space Switch
    'spaceSwitchTargets':        [],                        # node(s)
}


# Anciens noms (scripts écrits avant les nouveaux moduleTypes).
BASE_SETTINGS = JNT_SETTINGS


# moduleType -> settings.
SETTINGS = {
    "Simple_Jnt": JNT_SETTINGS,
    "Simple_Ctrl": CTRL_SETTINGS,
    "Simple_Fk": SIMPLE_FK_SETTINGS,
    "Simple_Ik": SIMPLE_IK_SETTINGS,
    "Simple_Spine": SPINE_SETTINGS,
    "Simple_Ribbon": RIBBON_SETTINGS,
    "Limb": LIMB_SETTINGS,
    "Limb_Arm": ARM_SETTINGS,
    "Limb_LegBiped": LEG_BIPED_SETTINGS,
    "Limb_LegQuadruped": LEG_QUADRUPED_SETTINGS,
    "Limb_Clavicle": CLAVICLE_SETTINGS,
    "Limb_Finger": FINGER_SETTINGS,
    "Limb_Foot": FOOT_SETTINGS,
    "Limb_Metacarpal": METACARPAL_SETTINGS,
    "Limb_SpineRibbon": SPINE_RIBBON_SETTINGS,
}
