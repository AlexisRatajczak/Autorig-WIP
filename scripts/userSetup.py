print("FACIAL_PIPELINE startup")

from shelve import facialRig_shelve
from importlib import reload
reload(facialRig_shelve)

facialRig_shelve.create_shelve_facial_rig()