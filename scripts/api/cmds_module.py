# ====================================================================================================================
# API - MODULE
# ====================================================================================================================
#
#   Modules d'autorig (guides) : les mêmes classes Guides que l'UI, trouvées par leur moduleType (registry).
#   Un module s'utilise par son instance Guides, son data node ('*_GUIDE_DATA') ou un de ses guides.
#
#       from api import module, module_settings
#
#       module.create_rig_data("Dragon")
#       spine = module.create_spine(rig_data="Dragon")
#       arm = module.create_arm(side="Left", parent=spine.guides[-1], rig_data="Dragon",
#                               settings={"useRibbon": 1, "stretchIk": 1})
#       module.mirror_module(arm)
#       module.build_rig("Dragon")
#
#   MODULE TYPES (fonctions create / build -> moduleType ; clé de MODULE_TYPES = nom sans create_)
#       create_jnt / build_jnt                       Simple_Jnt           Chaîne de joints simple (un ctrl par joint)
#       create_ctrl_module / build_ctrl_module       Simple_Ctrl          Un ctrl seul (root guide), sans joint
#       create_simple_fk / build_simple_fk           Simple_Fk            Chaîne FK
#       create_simple_ik / build_simple_ik           Simple_Ik            Chaîne IK (pole vector, stretch)
#       create_spine / build_spine                   Simple_Spine         Spline IK (bassin -> poitrine)
#       create_ribbon_module / build_ribbon          Simple_Ribbon        Ruban NURBS
#       create_limb / build_limb                     Limb                 Membre IK/FK (3 joints), stretch, ruban optionnel
#       create_arm / build_arm                       Limb_Arm             Bras : épaule, coude, poignet
#       create_leg_biped / build_leg_biped           Limb_LegBiped        Jambe bipède : hanche, genou, cheville
#       create_leg_quadruped / build_leg_quadruped   Limb_LegQuadruped    Jambe quadrupède : hanche, genou, jarret, pied
#       create_clavicle / build_clavicle             Limb_Clavicle        Clavicule (IK 2 joints)
#       create_finger / build_finger                 Limb_Finger          Doigt (4 à 5 joints)
#       create_foot / build_foot                     Limb_Foot            Pied (cheville -> orteils, pivots heel / tiptoe / bank)
#       create_metacarpal / build_metacarpal         Limb_Metacarpal      Métacarpe (2 joints)
#       create_spine_ribbon / build_spine_ribbon     Limb_SpineRibbon     Colonne en ruban (5 guides ou plus)
#       create_face_brows                            Face_Brows           Sourcil : joints simples sous un parent + ruban NURBS
#       create_face_lips                             Face_Lips            Lèvre (upperLip / lowerLip), idem
#       create_face_eyelids                          Face_Eyelids         Paupière (upperLid / lowerLid), idem
#       create_face_eye                              Face_Eye             Œil (aim + FK), module Eye
#       create_tweaker                               Tweaker_Base         Joint + ctrl attaché à un petit NURBS (switch attach)
#       create_tweaker_curve                         Tweaker_Curve        Tweakers pilotant une spline IK + ctrls qui la suivent
#       create_corrective                            Corrective_Base      2 ctrls + joints sous un '_rbf_grp', suivent le parent
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   TYPES
#       MODULE_TYPES, list_module_types(), resolve_module_type(module_type)  - api key / ancien nom -> moduleType
#       get_module_class(module_type), get_module_attributes(module_type)
#       get_joint_limits(module_type), check_joint_count(module_type, count)
#       get_default_settings(module_type)                       - dict complet des attributs (valeurs par défaut)
#
#   CREATE
#       create_module(module_type, name, side, index, parent, rig_data, settings, guides)
#       create_<type>(name, side, parent, rig_data, settings, guides)   - un par moduleType (voir MODULE TYPES)
#
#   SCENE
#       list_modules(module_type, rig_data), get_module(module)
#       get_module_attribute / set_module_attribute / set_module_attributes
#       add_guide, duplicate_module, mirror_module, delete_module, update_guides
#
#   RIG DATA
#       create_rig_data(rig_name), list_rig_data(), get_rig_name(rig_data), connect_to_rig(module, rig_data)
#       move_to_rig_data(modules, rig_data), delete_rig_data(rig_data, with_modules), build_rig(rig_data)
#
#   GUIDES
#       get_root_guide(module), get_module_guides(module, roots_only), get_guide_modules(guides)
#       get_module_parents(modules), selected_guides()
#       set_guides_draw_on_top(guides, state), scale_guide_shapes(guides, factor)
#
#   BUILD (un module seul : création + joints / guides + attributs + son Builder)
#       get_joint_chain(joints, count), place_guides(module, targets)
#       build_module(module_type, joints, attributes, name, side, rig_data, parent, guides, delete_guides)
#       build_<type>(joints, attributes, name, side, rig_data, parent, guides)  - un par moduleType
#       build_modules(modules, rig_data)                        - Builders de modules existants (sans le rig)
#
#   Exemples complets de settings / attributes : api.module_settings.
#
# ====================================================================================================================

import maya.cmds as cmds

from core.autorig.modules import registry
from core.autorig.modules import custom_attributes
from core.autorig.modules import channel_settings
from core.autorig.modules import update_guides as update_guides_utilities
from core.autorig.rigData import init_rigData
from core.autorig.build import prebuild
from core.autorig.build import mainbuild
from core.autorig.build import postbuild
from core.utilities import guide_utilities

from importlib import reload

reload(registry)
reload(custom_attributes)
reload(channel_settings)
reload(update_guides_utilities)
reload(init_rigData)
reload(prebuild)
reload(mainbuild)
reload(postbuild)
reload(guide_utilities)


__all__ = [
    # types
    "MODULE_TYPES", "list_module_types", "resolve_module_type", "get_module_class", "get_module_attributes",
    "get_joint_limits", "check_joint_count", "get_default_settings",
    # create
    "create_module",
    "create_jnt",
    "create_ctrl_module",
    "create_simple_fk",
    "create_simple_ik",
    "create_spine",
    "create_ribbon_module",
    "create_limb",
    "create_arm",
    "create_leg_biped",
    "create_leg_quadruped",
    "create_clavicle",
    "create_finger",
    "create_foot",
    "create_metacarpal",
    "create_spine_ribbon",
    "create_eye",
    "create_face_brows",
    "create_face_lips",
    "create_face_eyelids",
    "create_face_eye",
    "create_tweaker",
    "create_tweaker_curve",
    "create_corrective",
    # scene
    "list_modules", "get_module", "get_module_attribute", "set_module_attribute", "set_module_attributes",
    "add_guide", "duplicate_module", "mirror_module", "delete_module", "update_guides",
    # rig data
    "create_rig_data", "list_rig_data", "get_rig_name", "connect_to_rig", "move_to_rig_data", "delete_rig_data",
    "build_rig",
    # guides
    "get_root_guide", "get_module_guides", "get_guide_modules", "get_module_parents", "selected_guides",
    "set_guides_draw_on_top", "scale_guide_shapes",
    # build
    "get_joint_chain", "place_guides", "build_module", "build_modules",
    "build_jnt",
    "build_ctrl_module",
    "build_simple_fk",
    "build_simple_ik",
    "build_spine",
    "build_ribbon",
    "build_limb",
    "build_arm",
    "build_leg_biped",
    "build_leg_quadruped",
    "build_clavicle",
    "build_finger",
    "build_foot",
    "build_metacarpal",
    "build_spine_ribbon",
    # anciens noms
    "create_base", "build_base",
]


SIDES = ("Center", "Left", "Right")

RIG_DATA_SUFFIX = "_RIG_DATA"

# api key -> moduleType (MODULE_NAME de core/autorig/modules/<dossier>/guides.py).
MODULE_TYPES = {
    "jnt": "Simple_Jnt",
    "ctrl": "Simple_Ctrl",
    "simple_fk": "Simple_Fk",
    "simple_ik": "Simple_Ik",
    "spine": "Simple_Spine",
    "ribbon": "Simple_Ribbon",
    "limb": "Limb",
    "arm": "Limb_Arm",
    "leg_biped": "Limb_LegBiped",
    "leg_quadruped": "Limb_LegQuadruped",
    "clavicle": "Limb_Clavicle",
    "finger": "Limb_Finger",
    "foot": "Limb_Foot",
    "metacarpal": "Limb_Metacarpal",
    "spine_ribbon": "Limb_SpineRibbon",
    "eye": "Eye",
    "face_brows": "Face_Brows",
    "face_lips": "Face_Lips",
    "face_eyelids": "Face_Eyelids",
    "face_eye": "Face_Eye",
    "tweaker": "Tweaker_Base",
    "tweaker_curve": "Tweaker_Curve",
    "corrective": "Corrective_Base",
}

# Anciens moduleTypes (avant le renommage des modules) -> moduleType actuel.
LEGACY_MODULE_TYPES = {
    "base": "Simple_Jnt",
    "Base": "Simple_Jnt",
    "SimpleFk": "Simple_Fk",
    "SimpleIk": "Simple_Ik",
    "Spine": "Simple_Spine",
    "Ribbon": "Simple_Ribbon",
    "Arm": "Limb_Arm",
    "legBiped": "Limb_LegBiped",
    "LegBiped": "Limb_LegBiped",
    "legQuadruped": "Limb_LegQuadruped",
    "LegQuadruped": "Limb_LegQuadruped",
    "Clavicle": "Limb_Clavicle",
    "Finger": "Limb_Finger",
    "Foot": "Limb_Foot",
    "Metacarpal": "Limb_Metacarpal",
    "SpineRibbon": "Limb_SpineRibbon",
    "BasicCtrl": "Simple_Ctrl",
}

# Modules dont la chaîne de joints est portée par l'attribut 'ribbonJointGuides' (1 guide : le root).
RIBBON_MODULE_TYPES = ("Simple_Ribbon",)

# Nombre de joints / guides acceptés : (min, max), max None = pas de limite. Par défaut :
# (AUTO_GUIDES ou 1, MAX_GUIDES) de la classe Guides. Ruban : sa chaîne compte au moins 2 joints.
JOINT_LIMITS = {
    "Simple_Ribbon": (2, None),
}


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def _side(side):
    """'C' / 'L' / 'R' (ou nom complet, casse libre) -> 'Center' / 'Left' / 'Right'."""

    for name in SIDES:
        if str(side).lower() in (name.lower(), name[0].lower()):
            return name

    raise ValueError(f"Side '{side}' invalide (attendu : {', '.join(SIDES)}).")


def _rig_name(rig_data):
    """Nom du rig, qu'on passe 'Dragon', 'Dragon_RIG_DATA' ou un RigData."""

    rig_data = getattr(rig_data, "rig_name", None) or getattr(rig_data, "data_node", None) or getattr(rig_data, "name", rig_data)

    return rig_data[: -len(RIG_DATA_SUFFIX)] if rig_data.endswith(RIG_DATA_SUFFIX) else rig_data


def _rig_node(rig_data):
    return f"{_rig_name(rig_data)}{RIG_DATA_SUFFIX}"


# ==========================================================
# TYPES
# ==========================================================

def list_module_types():
    """moduleTypes disponibles (MODULE_NAME de chaque core/autorig/modules/<dossier>/guides.py)."""

    return list(registry.list_module_types())


def resolve_module_type(module_type):
    """moduleType actuel depuis un moduleType, une clé de l'api ('arm') ou un ancien nom ('Arm', 'base')."""

    if module_type in MODULE_TYPES.values():
        return module_type

    if module_type in MODULE_TYPES:
        return MODULE_TYPES[module_type]

    return LEGACY_MODULE_TYPES.get(module_type, module_type)


def get_module_class(module_type):
    """Classe Guides d'un moduleType (ex: 'Limb_Arm', 'arm' ou 'Arm'), ou erreur s'il n'existe pas."""

    module_type = resolve_module_type(module_type)
    cls = registry.get_module_class(module_type)

    if not cls:
        raise ValueError(f"moduleType '{module_type}' inconnu (disponibles : {', '.join(list_module_types())}).")

    return cls


def get_module_attributes(module_type):
    """{attribut: définition} (ATTRIBUTES, d'après attributes.json) d'un moduleType."""

    return dict(get_module_class(module_type).ATTRIBUTES)


def get_joint_limits(module_type):
    """(min, max) de joints / guides d'un moduleType (max None = pas de limite)."""

    module_type = resolve_module_type(module_type)

    if module_type in JOINT_LIMITS:
        return JOINT_LIMITS[module_type]

    cls = get_module_class(module_type)

    return (cls.AUTO_GUIDES or 1, cls.MAX_GUIDES)


def check_joint_count(module_type, count):
    """Erreur si 'count' joints / guides sort des limites du moduleType (get_joint_limits)."""

    minimum, maximum = get_joint_limits(module_type)

    if count < minimum or (maximum is not None and count > maximum):

        expected = f"{minimum}" if minimum == maximum else (
            f"au moins {minimum}" if maximum is None else f"entre {minimum} et {maximum}"
        )

        raise ValueError(f"{resolve_module_type(module_type)} : {count} joint(s) / guide(s) donné(s), {expected} attendu(s).")

    return count


def get_default_settings(module_type):

    """
    Dict 'settings' complet d'un moduleType avec ses valeurs par défaut (lues sur sa classe Guides) :
    enums par nom, vecteurs en tuple, messages vides. Sans baseName / side / index / moduleType.
    """

    settings = {}

    for attribute, definition in get_module_class(module_type).ATTRIBUTES.items():

        if attribute in ("baseName", "side", "index", "moduleType", "parent", "rigData", "rootGuide", "guides"):
            continue

        kind = definition.get("at")
        value = definition.get("value")

        if kind == "message":
            value = [] if definition.get("multi") else None

        elif kind == "enum":
            names = (definition.get("enumName") or "").split(":")
            value = names[int(value or 0)] if names else value

        elif kind == "double3":
            value = tuple(value or (0.0, 0.0, 0.0))

        settings[attribute] = value

    return settings


# ==========================================================
# CREATE
# ==========================================================

def create_module(module_type, name=None, side="Center", index=0, parent=None, rig_data=None, settings=None, guides=None):

    """
    Crée un module 'module_type' (data node, root guide, guides) et retourne son instance Guides.

    module_type : moduleType ('Limb_Arm'), clé de l'api ('arm') ou ancien nom ('Arm').
    name        : baseName (DEFAULT_NAME du module par défaut).
    side        : 'Center' / 'Left' / 'Right' (ou 'C' / 'L' / 'R').
    index       : index de départ (incrémenté s'il est déjà pris).
    parent      : guide sous lequel ranger le module, ou None (la sélection n'est PAS utilisée).
    rig_data    : rig auquel connecter le module ('Dragon' ou 'Dragon_RIG_DATA').
    settings    : {attribut: valeur} appliqués après la création (enum par nom ou index,
                  message par node ou liste de nodes). Exemples : api.module_settings.
    guides      : nombre total de guides voulu (ajoutés après les guides auto), dans les limites du module.
    """

    module_type = resolve_module_type(module_type)
    cls = get_module_class(module_type)

    if guides:
        check_joint_count(module_type, int(guides))

    # Sans parent explicite, Guides prendrait la sélection : on la vide.
    selection = cmds.ls(selection=True) or []

    if parent is None:
        cmds.select(clear=True)

    try:
        instance = cls(name or cls.DEFAULT_NAME, side=_side(side), index=index, parent=getattr(parent, "root", parent))
        instance.create()

        # create() names the module from the attributes.json defaults (baseName / side): write the asked
        # name / side (rename: free index, nodes renamed, data node naming attributes updated).
        if name or _side(side) != instance.side:
            instance.rename(name=name or None, side=_side(side))
    finally:
        if selection:
            cmds.select(selection, replace=True)
        else:
            cmds.select(clear=True)

    if guides:
        while len(instance.guides) < int(guides) and not instance.has_reached_max_guides():
            instance.add_guide()

    if settings:
        set_module_attributes(instance, settings)

    if rig_data:
        connect_to_rig(instance, rig_data)

    return instance


def create_jnt(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Simple_Jnt - Chaîne de joints simple (un ctrl par joint).
    settings : module_settings.JNT_SETTINGS (valeurs par défaut : get_default_settings("Simple_Jnt")).
    """

    return create_module("Simple_Jnt", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_ctrl_module(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Simple_Ctrl - Un ctrl seul (root guide), sans joint.
    settings : module_settings.CTRL_SETTINGS (valeurs par défaut : get_default_settings("Simple_Ctrl")).
    """

    return create_module("Simple_Ctrl", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_simple_fk(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Simple_Fk - Chaîne FK.
    settings : module_settings.SIMPLE_FK_SETTINGS (valeurs par défaut : get_default_settings("Simple_Fk")).
    """

    return create_module("Simple_Fk", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_simple_ik(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Simple_Ik - Chaîne IK (pole vector, stretch).
    settings : module_settings.SIMPLE_IK_SETTINGS (valeurs par défaut : get_default_settings("Simple_Ik")).
    """

    return create_module("Simple_Ik", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_spine(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Simple_Spine - Spline IK (bassin -> poitrine).
    settings : module_settings.SPINE_SETTINGS (valeurs par défaut : get_default_settings("Simple_Spine")).
    """

    return create_module("Simple_Spine", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_ribbon_module(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None, joint_guides=None):

    """
    Simple_Ribbon - Ruban NURBS.
    joint_guides : chaîne du ruban (guides ou joints, 2 ou plus), raccourci de settings['ribbonJointGuides'].
    settings : module_settings.RIBBON_SETTINGS (valeurs par défaut : get_default_settings("Simple_Ribbon")).
    """

    settings = dict(settings or {})

    if joint_guides:
        check_joint_count("Simple_Ribbon", len(joint_guides))
        settings["ribbonJointGuides"] = list(joint_guides)

    return create_module("Simple_Ribbon", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_limb(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb - Membre IK/FK (3 joints), stretch, ruban optionnel.
    settings : module_settings.LIMB_SETTINGS (valeurs par défaut : get_default_settings("Limb")).
    """

    return create_module("Limb", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_arm(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_Arm - Bras : épaule, coude, poignet.
    settings : module_settings.ARM_SETTINGS (valeurs par défaut : get_default_settings("Limb_Arm")).
    """

    return create_module("Limb_Arm", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_leg_biped(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_LegBiped - Jambe bipède : hanche, genou, cheville.
    settings : module_settings.LEG_BIPED_SETTINGS (valeurs par défaut : get_default_settings("Limb_LegBiped")).
    """

    return create_module("Limb_LegBiped", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_leg_quadruped(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_LegQuadruped - Jambe quadrupède : hanche, genou, jarret, pied.
    settings : module_settings.LEG_QUADRUPED_SETTINGS (valeurs par défaut : get_default_settings("Limb_LegQuadruped")).
    """

    return create_module("Limb_LegQuadruped", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_clavicle(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_Clavicle - Clavicule (IK 2 joints).
    settings : module_settings.CLAVICLE_SETTINGS (valeurs par défaut : get_default_settings("Limb_Clavicle")).
    """

    return create_module("Limb_Clavicle", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_finger(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_Finger - Doigt (4 à 5 joints).
    settings : module_settings.FINGER_SETTINGS (valeurs par défaut : get_default_settings("Limb_Finger")).
    """

    return create_module("Limb_Finger", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_foot(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_Foot - Pied (cheville -> orteils, pivots heel / tiptoe / bank).
    settings : module_settings.FOOT_SETTINGS (valeurs par défaut : get_default_settings("Limb_Foot")).
    """

    return create_module("Limb_Foot", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_metacarpal(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_Metacarpal - Métacarpe (2 joints).
    settings : module_settings.METACARPAL_SETTINGS (valeurs par défaut : get_default_settings("Limb_Metacarpal")).
    """

    return create_module("Limb_Metacarpal", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_spine_ribbon(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):

    """
    Limb_SpineRibbon - Colonne en ruban (5 guides ou plus).
    settings : module_settings.SPINE_RIBBON_SETTINGS (valeurs par défaut : get_default_settings("Limb_SpineRibbon")).
    """

    return create_module("Limb_SpineRibbon", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_eye(name=None, side="Left", parent=None, rig_data=None, settings=None, up_object=None):

    """
    Eye - Œil : joint (guide root) qui vise un ctrl d'aim (locator '{module}_aim_PIVOT' devant l'œil),
    contrainte d'aim de matrix. up_object : objet up de l'aim (n'importe quel node, un guide devient son
    joint au build) ; sinon up monde. settings : aimAxis, upAxis, aimCtrlShape, aimCtrlSize...
    """

    instance = create_module("Eye", name, side, parent=parent, rig_data=rig_data, settings=settings)

    if up_object:
        set_module_attributes(instance, {"upObject": getattr(up_object, "root", up_object)})

    return instance


def _create_face(module_type, name, side, parent, rig_data, settings, guides, surface):
    """create_module + la surface du ruban ('faceSurface') si donnée."""

    instance = create_module(module_type, name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)

    if surface:
        set_module_attributes(instance, {"faceSurface": surface})

    return instance


def create_face_brows(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None, surface=None):

    """
    Face_Brows - Sourcil : joint + ctrl principal (guide root, ex: mainBrow), un joint + ctrl simple par guide sous
    lui, et si 'surface' (NURBS) est donnée : copie skinnée aux joints simples, un ctrl + joint par segment.
    guides : nombre total de guides (root compris). settings : ribbonPlacement, ribbonControlCount...
    """

    return _create_face("Face_Brows", name, side, parent, rig_data, settings, guides, surface)


def create_face_lips(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None, surface=None):
    """Face_Lips - Une lèvre par module (upperLip, lowerLip), même construction que create_face_brows."""

    return _create_face("Face_Lips", name, side, parent, rig_data, settings, guides, surface)


def create_face_eyelids(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None, surface=None):
    """Face_Eyelids - Une paupière par module (upperLid, lowerLid), même construction que create_face_brows."""

    return _create_face("Face_Eyelids", name, side, parent, rig_data, settings, guides, surface)


def create_face_eye(name=None, side="Left", parent=None, rig_data=None, settings=None, up_object=None):
    """Face_Eye - Module Eye (aim + FK) de la famille visage. up_object : voir create_eye."""

    instance = create_module("Face_Eye", name, side, parent=parent, rig_data=rig_data, settings=settings)

    if up_object:
        set_module_attributes(instance, {"upObject": getattr(up_object, "root", up_object)})

    return instance


def create_tweaker(name=None, side="Left", parent=None, rig_data=None, settings=None):

    """
    Tweaker_Base - Un joint + ctrl sur le guide root, attaché (follicule) à un petit NURBS créé sur le guide
    (normale = surfaceAxis du guide). Attribut 'attach' (0 - 1) sur le ctrl : suit le NURBS ou reste sous son parent.
    settings : attach, surfaceSize, surfaceAxis...
    """

    return create_module("Tweaker_Base", name, side, parent=parent, rig_data=rig_data, settings=settings)


def create_tweaker_curve(name=None, side="Left", parent=None, rig_data=None, settings=None, guides=None):

    """
    Tweaker_Curve - Ctrl + joint principal (guide root) ; un tweaker (ctrl + joint attaché à un petit NURBS, switch
    'attach') par guide pilote, qui pilotent la courbe d'une spline IK ; un ctrl + joint (skin) suit chaque joint IK.
    guides : nombre total de guides (root compris, 3 minimum). settings : ikJointCount, curveStretch, attach...
    """

    return create_module("Tweaker_Curve", name, side, parent=parent, rig_data=rig_data, settings=settings, guides=guides)


def create_corrective(name=None, side="Left", parent=None, rig_data=None, settings=None):

    """
    Corrective_Base - 2 guides (in / out) : un ctrl + joint chacun sous un groupe '_rbf_grp' (à piloter par un RBF),
    qui suivent le joint du guide parent. Correctives automatiques des membres : setting 'correctives' sur les
    modules arm / leg_biped / clavicle / finger / foot (guides de correctives + RBF au build).
    settings : correctiveCtrlSize, guide0Name, guide1Name...
    """

    return create_module("Corrective_Base", name, side, parent=parent, rig_data=rig_data, settings=settings)


def create_base(name=None, side="Center", parent=None, rig_data=None, settings=None, guides=None):
    """Ancien nom de create_jnt (moduleType 'Simple_Jnt')."""

    return create_jnt(name, side, parent, rig_data, settings, guides)



# ==========================================================
# SCENE
# ==========================================================

def list_modules(module_type=None, rig_data=None):
    """Modules de la scène (instances Guides), filtrés par moduleType et / ou par rig data."""

    module_type = resolve_module_type(module_type) if module_type else None

    if rig_data:
        data_nodes = guide_utilities.list_modules(_rig_node(rig_data))
    else:
        data_nodes = update_guides_utilities.list_data_nodes()

    modules = []

    for data_node in data_nodes:

        instance = registry.load_guide(data_node)

        if instance and (module_type is None or instance.MODULE_NAME == module_type):
            modules.append(instance)

    return modules


def get_module(module):

    """Instance Guides d'un module : instance telle quelle, data node ('*_GUIDE_DATA') ou un de ses guides."""

    if hasattr(module, "data_node"):
        return module

    node = getattr(module, "name", module)

    if not cmds.objExists(node):
        raise ValueError(f"'{node}' n'existe pas.")

    if cmds.nodeType(node) != "network":
        node = registry.get_base_guides_class().get_data_node(node)

    instance = registry.load_guide(node) if node else None

    if not instance:
        raise ValueError(f"Aucun module trouvé pour '{module}'.")

    return instance


def get_module_attribute(module, attribute):
    """Valeur d'un attribut du data node du module (enum : index)."""

    return cmds.getAttr(f"{get_module(module).data_node}.{attribute}")


def set_module_attribute(module, attribute, value):

    """
    Set un attribut du data node du module (Guides.set_attribute). Un enum accepte son nom (ex: 'RP_RP')
    ou son index ; un attribut message un node, ou une liste de nodes s'il est multi.
    'customAttributes' accepte le JSON, un dict {"separator", "attributes"} ou une liste d'attributs :

        set_module_attribute(arm, "customAttributes", [
            {"name": "blink", "type": "float", "default": 0, "min": 0, "max": 1},
            {"name": "mode", "type": "enum", "enum": ["Off", "Soft", "Hard"], "default": "Soft"},
            {"name": "offset", "type": "vector", "default": [0, 1, 0]},
            {"name": "tint", "type": "color", "default": [1, 0.5, 0]},
            {"name": "twist", "type": "angle", "default": 90, "min": -180, "max": 180},
            {"name": "note", "type": "string", "default": "texte"},
            {"name": "sepEyes", "niceName": "EYES", "type": "separator"},     # nouveau séparateur
            {"name": "lookAt", "type": "float"},                               # rangé sous EYES
        ])

    Types : float, int, bool, enum, angle (degrés), distance, vector, color, string, separator.

    'channelSettings' (lock / hide / limites des ctrls ; limbs : ctrls FK) accepte le JSON ou un dict :

        set_module_attribute(arm, "channelSettings", {
            "sx": {"lock": True, "hide": True}, "sy": {"lock": True, "hide": True}, "sz": {"lock": True, "hide": True},
            "rx": {"min": -45, "max": 90},                                     # degrés
            "v": {"hide": True},
        })
    """

    instance = get_module(module)

    plug = f"{instance.data_node}.{attribute}"

    if attribute == "customAttributes" and not isinstance(value, str):
        data = custom_attributes.parse(value)
        value = custom_attributes.dump(data["separator"], data["attributes"])

    if attribute == "channelSettings" and not isinstance(value, str):
        value = channel_settings.dump(value)

    if cmds.objExists(plug) and cmds.getAttr(plug, type=True) == "message":

        instance.unlock_attributes([attribute])

        try:
            return _connect_message(instance.data_node, attribute, value)
        finally:
            instance.lock_attributes()

    if isinstance(value, str) and cmds.objExists(plug) and cmds.getAttr(plug, type=True) == "enum":

        names = cmds.attributeQuery(attribute, node=instance.data_node, listEnum=True)[0].split(":")

        if value not in names:
            raise ValueError(f"'{value}' n'est pas une valeur de '{plug}' ({', '.join(names)}).")

        value = names.index(value)

    return instance.set_attribute(attribute, value)


def _connect_message(data_node, attribute, value):

    """Connecte 'value' (node, ou liste si l'attribut est multi) à l'attribut message (anciennes connexions retirées)."""

    plug = f"{data_node}.{attribute}"

    nodes = [getattr(node, "root", getattr(node, "name", node)) for node in (value if isinstance(value, (list, tuple)) else [value]) if node]

    multi = cmds.attributeQuery(attribute, node=data_node, multi=True)

    # listConnections(connections=True) : [plug du data node, source, ...].
    connections = cmds.listConnections(plug, source=True, destination=False, plugs=True, connections=True) or []

    for own, source in zip(connections[::2], connections[1::2]):
        cmds.disconnectAttr(source, own)

    if multi:
        for index in cmds.getAttr(plug, multiIndices=True) or []:
            cmds.removeMultiInstance(f"{plug}[{index}]", b=True)

    for index, node in enumerate(nodes if multi else nodes[:1]):
        cmds.connectAttr(f"{node}.message", f"{plug}[{index}]" if multi else plug, force=True)

    return data_node


def set_module_attributes(module, settings):
    """set_module_attribute pour chaque {attribut: valeur} de 'settings'."""

    instance = get_module(module)

    for attribute, value in settings.items():
        set_module_attribute(instance, attribute, value)

    return instance


def add_guide(module, offset=None):
    """Ajoute un guide à la chaîne du module (limité par MAX_GUIDES). Retourne l'instance."""

    instance = get_module(module)
    instance.add_guide(offset=offset)

    return instance


def duplicate_module(module):
    """Copie du module et de ses modules enfants. Retourne la nouvelle instance."""

    return get_module(module).duplicate()


def mirror_module(module, side="Right", axis="YZ"):
    """Miroir du module et de ses modules enfants. Retourne la nouvelle instance."""

    return get_module(module).create_mirror(replace_side=_side(side), axis=axis)


def delete_module(module):
    """Supprime le module (data node, root et guides)."""

    return get_module(module).delete()


def update_guides(modules=None, remove_obsolete=False, dry_run=False):
    """Met à jour les attributs des modules (tous par défaut) d'après leur attributes.json."""

    data_nodes = [get_module(module).data_node for module in modules] if modules else None

    return update_guides_utilities.update_guides(data_nodes, remove_obsolete=remove_obsolete, dry_run=dry_run)


# ==========================================================
# RIG DATA
# ==========================================================

def create_rig_data(rig_name):
    """Crée le node '{rig_name}_RIG_DATA' (ou reprend celui qui existe). Retourne le RigData."""

    rig_name = _rig_name(rig_name)

    rig_data = init_rigData.RigData(rig_name)

    if cmds.objExists(f"{rig_name}{RIG_DATA_SUFFIX}"):
        rig_data.data_node = f"{rig_name}{RIG_DATA_SUFFIX}"
    else:
        rig_data.create()

    return rig_data


def list_rig_data():
    """Nodes '*_RIG_DATA' de la scène."""

    return guide_utilities.list_rig_data()


def get_rig_name(rig_data):
    """rigName stocké sur le node RIG_DATA."""

    return guide_utilities.rig_name(_rig_node(rig_data))


def connect_to_rig(module, rig_data):
    """Connecte le module au node RIG_DATA du rig ('Dragon' ou 'Dragon_RIG_DATA')."""

    instance = get_module(module)
    instance.connect_rig_data(_rig_name(rig_data))

    return instance


def move_to_rig_data(modules, rig_data):
    """Déconnecte les modules de leur RIG_DATA et les connecte à 'rig_data' (None = juste déconnecter)."""

    data_nodes = [get_module(module).data_node for module in modules]

    return guide_utilities.move_to_rig_data(data_nodes, _rig_node(rig_data) if rig_data else None)


def delete_rig_data(rig_data, with_modules=False):
    """Supprime le node RIG_DATA (et ses modules avec 'with_modules'). Retourne les modules supprimés."""

    return guide_utilities.delete_rig_data(_rig_node(rig_data), with_modules=with_modules)


def build_rig(rig_data):
    """Build complet d'un rig, comme le bouton Build : PreBuild -> MainBuild -> PostBuild. Retourne le MainBuild."""

    node = _rig_node(rig_data)

    if not cmds.objExists(node):
        raise ValueError(f"'{node}' n'existe pas.")

    pre = prebuild.PreBuild(node)
    main = mainbuild.MainBuild(pre.hierarchy_data)
    postbuild.PostBuild(node)

    return main


# ==========================================================
# GUIDES
# ==========================================================

def get_root_guide(module):
    """Root guide du module."""

    return guide_utilities.root_guide(get_module(module).data_node)


def get_module_guides(module, roots_only=False):
    """Root, guides et pivots ('*_PIVOT') du module."""

    return guide_utilities.module_guides(get_module(module).data_node, roots_only=roots_only)


def get_guide_modules(guides):
    """Data nodes des modules qui possèdent 'guides'."""

    return guide_utilities.guide_modules(guides)


def get_module_parents(modules):
    """{data node: data node parent} d'après la hiérarchie des guides dans la scène."""

    return guide_utilities.module_parents([get_module(module).data_node for module in modules])


def selected_guides():
    """Guides sélectionnés dans Maya (root, guides[], pivots)."""

    return guide_utilities.selected_guides()


def set_guides_draw_on_top(guides, state=True):
    """alwaysDrawOnTop sur les shapes des guides. 'guides' : guides, ou un module (tous ses guides)."""

    return guide_utilities.set_draw_on_top(_guides(guides), state)


def scale_guide_shapes(guides, factor):
    """Scale des shapes des guides autour de chaque guide (le transform n'est pas touché)."""

    return guide_utilities.scale_guide_shapes(_guides(guides), factor)


def _guides(guides):
    """Liste de guides depuis des guides, un module ou une liste de modules."""

    items = guides if isinstance(guides, (list, tuple)) else [guides]
    result = []

    for item in items:
        if hasattr(item, "data_node") or (isinstance(item, str) and cmds.objExists(item) and cmds.nodeType(item) == "network"):
            result.extend(get_module_guides(item))
        else:
            result.append(getattr(item, "name", item))

    return result


# ==========================================================
# BUILD (un module seul)
# ==========================================================
#
#   Une fonction par Builder : crée le module, le place sur une chaîne de joints existante ('joints') ou sur
#   'guides', applique 'attributes' (exemples complets : api.module_settings) puis lance SON Builder via
#   MainBuild, comme le build complet mais pour ce seul module. Retourne le Builder.
#
#       arm = module.build_arm(joints="L_shoulder_jnt", attributes=dict(module_settings.ARM_SETTINGS, useRibbon=1), side="L")
#

def get_joint_chain(joints, count=None):

    """Joints d'une chaîne : liste telle quelle, ou joint racine + premier enfant joint à chaque niveau."""

    if isinstance(joints, (list, tuple)):
        chain = [getattr(joint, "name", joint) for joint in joints]

    else:
        chain = [getattr(joints, "name", joints)]

        while True:

            children = cmds.listRelatives(chain[-1], children=True, type="joint", fullPath=True) or []

            if not children:
                break

            chain.append(cmds.ls(children[0])[0])

    for joint in chain:
        if not cmds.objExists(joint):
            raise ValueError(f"Joint '{joint}' introuvable.")

    return chain[:count] if count else chain


def build_module(module_type, joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None,
                 guides=None, delete_guides=False):

    """
    Crée puis construit un module 'module_type' seul. Retourne son Builder.

    joints        : chaîne de joints existante (racine, ou liste) : les guides sont placés dessus. Racine : chaîne
                    suivie jusqu'au max du module. Ruban : la chaîne entière devient 'ribbonJointGuides'.
    attributes    : {attribut: valeur} du module (exemples : api.module_settings).
    rig_data      : rig ('Dragon' / 'Dragon_RIG_DATA') : connexion + couleurs et groupes du rig.
    parent        : guide parent du module.
    guides        : sans 'joints' : un élément par guide (le premier = root), node ou position [x, y, z].
    delete_guides : supprimer les guides du module une fois construit.
    """

    module_type = resolve_module_type(module_type)
    attributes = dict(attributes or {})
    is_ribbon = module_type in RIBBON_MODULE_TYPES

    if joints is not None:

        _, maximum = get_joint_limits(module_type)

        chain = get_joint_chain(joints, maximum if isinstance(joints, str) else None)

        check_joint_count(module_type, len(chain))

        if is_ribbon:
            # Ruban : 1 guide (root) ; la chaîne porte la surface.
            if not attributes.get("ribbonJointGuides"):
                attributes["ribbonJointGuides"] = chain
            chain = chain[:1]

        guides = chain

    guides = list(guides or [])

    if guides and joints is None and not is_ribbon:
        check_joint_count(module_type, len(guides))

    instance = create_module(
        module_type,
        name=name,
        side=side,
        parent=parent,
        rig_data=rig_data,
        settings=attributes,
        guides=(len(guides) or None) if not is_ribbon else None
    )

    place_guides(instance, guides)

    builder = build_modules([instance], rig_data=rig_data).get(instance.data_node)

    if delete_guides:
        instance.delete()

    return builder


def place_guides(module, targets):

    """Place les guides du module (root en premier) sur 'targets' : node (position + orientation) ou [x, y, z]."""

    instance = get_module(module)

    for guide, target in zip(instance.guides, targets):

        if isinstance(target, (list, tuple)):
            cmds.xform(guide, worldSpace=True, translation=list(target))
        else:
            cmds.matchTransform(guide, getattr(target, "name", target), position=True, rotation=True)

    return instance


def build_modules(modules, rig_data=None):

    """
    Construit 'modules' (instances, data nodes ou guides) avec MainBuild, sans passer par tout le rig
    (données collectées comme PreBuild). Retourne {data_node: Builder}.
    """

    data_nodes = [get_module(module).data_node for module in modules]

    # PreBuild sans son __init__ (qui lit et valide tout le rig) : seules ses méthodes de collecte servent.
    pre = prebuild.PreBuild.__new__(prebuild.PreBuild)
    pre.rig_data = _rig_node(rig_data) if rig_data else None
    pre.base_guides_class = registry.get_base_guides_class()
    pre.modules = data_nodes
    pre.data = {data_node: pre.collect_module_data(data_node) for data_node in data_nodes}

    for data_node in data_nodes:
        pre.validate_attributes(data_node)

    main = mainbuild.MainBuild(pre.build_rig_hierarchy())

    return dict(main.builders)


def build_jnt(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Jnt - Chaîne de joints simple (un ctrl par joint) (build_module).
    attributes : module_settings.JNT_SETTINGS.
    """

    return build_module("Simple_Jnt", joints, attributes, name, side, rig_data, parent, guides)


def build_ctrl_module(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Ctrl - Un ctrl seul (root guide), sans joint (build_module).
    attributes : module_settings.CTRL_SETTINGS.
    """

    return build_module("Simple_Ctrl", joints, attributes, name, side, rig_data, parent, guides)


def build_simple_fk(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Fk - Chaîne FK (build_module).
    attributes : module_settings.SIMPLE_FK_SETTINGS.
    """

    return build_module("Simple_Fk", joints, attributes, name, side, rig_data, parent, guides)


def build_simple_ik(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Ik - Chaîne IK (pole vector, stretch) (build_module).
    attributes : module_settings.SIMPLE_IK_SETTINGS.
    """

    return build_module("Simple_Ik", joints, attributes, name, side, rig_data, parent, guides)


def build_spine(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Spine - Spline IK (bassin -> poitrine) (build_module).
    attributes : module_settings.SPINE_SETTINGS.
    """

    return build_module("Simple_Spine", joints, attributes, name, side, rig_data, parent, guides)


def build_ribbon(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Simple_Ribbon - Ruban NURBS (build_module).
    attributes : module_settings.RIBBON_SETTINGS.
    """

    return build_module("Simple_Ribbon", joints, attributes, name, side, rig_data, parent, guides)


def build_limb(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb - Membre IK/FK (3 joints), stretch, ruban optionnel (build_module).
    attributes : module_settings.LIMB_SETTINGS.
    """

    return build_module("Limb", joints, attributes, name, side, rig_data, parent, guides)


def build_arm(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_Arm - Bras : épaule, coude, poignet (build_module).
    attributes : module_settings.ARM_SETTINGS.
    """

    return build_module("Limb_Arm", joints, attributes, name, side, rig_data, parent, guides)


def build_leg_biped(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_LegBiped - Jambe bipède : hanche, genou, cheville (build_module).
    attributes : module_settings.LEG_BIPED_SETTINGS.
    """

    return build_module("Limb_LegBiped", joints, attributes, name, side, rig_data, parent, guides)


def build_leg_quadruped(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_LegQuadruped - Jambe quadrupède : hanche, genou, jarret, pied (build_module).
    attributes : module_settings.LEG_QUADRUPED_SETTINGS.
    """

    return build_module("Limb_LegQuadruped", joints, attributes, name, side, rig_data, parent, guides)


def build_clavicle(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_Clavicle - Clavicule (IK 2 joints) (build_module).
    attributes : module_settings.CLAVICLE_SETTINGS.
    """

    return build_module("Limb_Clavicle", joints, attributes, name, side, rig_data, parent, guides)


def build_finger(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_Finger - Doigt (4 à 5 joints) (build_module).
    attributes : module_settings.FINGER_SETTINGS.
    """

    return build_module("Limb_Finger", joints, attributes, name, side, rig_data, parent, guides)


def build_foot(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_Foot - Pied (cheville -> orteils, pivots heel / tiptoe / bank) (build_module).
    attributes : module_settings.FOOT_SETTINGS.
    """

    return build_module("Limb_Foot", joints, attributes, name, side, rig_data, parent, guides)


def build_metacarpal(joints=None, attributes=None, name=None, side="Left", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_Metacarpal - Métacarpe (2 joints) (build_module).
    attributes : module_settings.METACARPAL_SETTINGS.
    """

    return build_module("Limb_Metacarpal", joints, attributes, name, side, rig_data, parent, guides)


def build_spine_ribbon(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):

    """
    Builder Limb_SpineRibbon - Colonne en ruban (5 guides ou plus) (build_module).
    attributes : module_settings.SPINE_RIBBON_SETTINGS.
    """

    return build_module("Limb_SpineRibbon", joints, attributes, name, side, rig_data, parent, guides)


def build_base(joints=None, attributes=None, name=None, side="Center", rig_data=None, parent=None, guides=None):
    """Ancien nom de build_jnt (moduleType 'Simple_Jnt')."""

    return build_jnt(joints, attributes, name, side, rig_data, parent, guides)
