# ====================================================================================================================
# METACARPAL BUILDER
# ====================================================================================================================
#
#   Same rig as the clavicle (limbClavicle -> simpleIk) on a 2 joint chain (metacarpal base -> knuckle): no IK / FK
#   switch, an SC IK ctrl under an FK ctrl.
#
#   JOINTS
#       {side}_{name}_{i}_jnt   - start (metacarpal base) and end (knuckle), joints[0] parented by MainBuild
#   CONTROLS
#       FK  {..start}_ctrl      - root ctrl on the start joint (controls[0], reparented by MainBuild): drives the
#                                 chain base, its rotation carries the IK ctrl
#       IK  {..end}_ctrl        - on the knuckle joint, UNDER the FK ctrl: aims the chain (SC ikHandle), orients the
#                                 knuckle joint
#       {..end}_attach_grp      - under the FK ctrl, stuck to the knuckle joint: child modules (finger) parent
#                                 their root ctrl on it, not on the IK ctrl (clavicle create_end_attach_group)
#   SETUP
#       simpleIk: SC ikHandle on the IK ctrl, knuckle orientation, optional stretch ('stretchIk'), Local / World
#       space switch on the IK ctrl (its Local space: the FK ctrl).
#
# ====================================================================================================================

from ..limbClavicle import builder as clavicle_builder

from importlib import reload

reload(clavicle_builder)


class Builder(clavicle_builder.Builder):

    # No joint label (the clavicle labels its base 'Collar').
    JOINT_TYPES = ()

    CHAIN_LABEL = "Metacarpal"
