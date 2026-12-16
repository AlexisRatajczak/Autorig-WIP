# ====================================================================================================================
# CHANNEL SETTINGS
# ====================================================================================================================
#
#   Format of the 'channelSettings' module setting: lock / hide / limits of the transform channels + visibility of
#   the module ctrls (ChannelSettingsWidget), applied by the build (Builder.apply_channel_settings) on
#   Builder.get_channel_controls() (every module ctrl; limbs: the FK ctrls). Pure Python (no Qt / Maya).
#
#   Stored as a JSON string on the data node, only the channels that differ from the default:
#
#       {
#           "tx": {"lock": true, "hide": true},
#           "rx": {"min": -45.0, "max": 90.0},          # degrees
#           "sx": {"lock": true, "min": 0.01},          # min only
#           "v":  {"hide": true}
#       }
#
#   lock : channel locked (shown greyed)   hide : not keyable, not in the channel box   min / max : transform
#   limit (None = no limit; rotations in degrees). Visibility has no limit.
#
#   CHANNELS, GROUPS, ATTRIBUTES, LIMIT_FLAGS   - channel keys, groups (translate / rotate / scale / visibility),
#                                                 Maya attribute and transformLimits flags of each channel
#   default_channel()           - {"lock": False, "hide": False, "min": None, "max": None}
#   normalize_channel(key, value) - typed channel settings
#   parse(value)                - {channel: settings} for every channel, from the stored string (or dict)
#   dump(settings)              - stored JSON string (default channels left out)
#   is_default(settings)        - True when nothing is locked / hidden / limited
#
# ====================================================================================================================

import json


CHANNELS = ("tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz", "v")

# (group label, channels) in display order.
GROUPS = (
    ("Translate", ("tx", "ty", "tz")),
    ("Rotate", ("rx", "ry", "rz")),
    ("Scale", ("sx", "sy", "sz")),
    ("Visibility", ("v",)),
)

ATTRIBUTES = {
    "tx": "translateX", "ty": "translateY", "tz": "translateZ",
    "rx": "rotateX", "ry": "rotateY", "rz": "rotateZ",
    "sx": "scaleX", "sy": "scaleY", "sz": "scaleZ",
    "v": "visibility",
}

# cmds.transformLimits (value flag, enable flag) of each limitable channel.
LIMIT_FLAGS = {
    "tx": ("translationX", "enableTranslationX"),
    "ty": ("translationY", "enableTranslationY"),
    "tz": ("translationZ", "enableTranslationZ"),
    "rx": ("rotationX", "enableRotationX"),
    "ry": ("rotationY", "enableRotationY"),
    "rz": ("rotationZ", "enableRotationZ"),
    "sx": ("scaleX", "enableScaleX"),
    "sy": ("scaleY", "enableScaleY"),
    "sz": ("scaleZ", "enableScaleZ"),
}


def default_channel():
    return {"lock": False, "hide": False, "min": None, "max": None}


def _number(value):

    if value is None or isinstance(value, bool) or (isinstance(value, str) and not value.strip()):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_channel(key, value):

    """Typed settings of channel 'key': lock / hide bools, min / max floats or None (swapped if reversed)."""

    value = value if isinstance(value, dict) else {}
    channel = default_channel()

    channel["lock"] = bool(value.get("lock"))
    channel["hide"] = bool(value.get("hide"))

    if key in LIMIT_FLAGS:

        minimum = _number(value.get("min"))
        maximum = _number(value.get("max"))

        if minimum is not None and maximum is not None and minimum > maximum:
            minimum, maximum = maximum, minimum

        channel["min"] = minimum
        channel["max"] = maximum

    return channel


def parse(value):

    """{channel: settings} for every channel (CHANNELS order) from the stored JSON string / dict. Invalid -> defaults."""

    data = value

    if isinstance(value, str):
        try:
            data = json.loads(value) if value.strip() else {}
        except ValueError:
            data = {}

    if not isinstance(data, dict):
        data = {}

    return {key: normalize_channel(key, data.get(key)) for key in CHANNELS}


def dump(settings):
    """Stored JSON string of 'settings' ({channel: settings}), default channels and keys left out."""

    parsed = parse(settings if isinstance(settings, (dict, str)) else {})
    compact = {}

    for key, channel in parsed.items():

        values = {name: value for name, value in channel.items() if value not in (False, None)}

        if values:
            compact[key] = values

    return json.dumps(compact) if compact else ""


def is_default(settings):
    """True when no channel is locked, hidden or limited."""

    return not dump(settings)
