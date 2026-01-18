### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   enum
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.enum import BaseEnum
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class IPForm(BaseEnum["IPForm"], enum.StrEnum):
    ANY = enum.auto()
    ADDRESS = enum.auto()
    NETWORK = enum.auto()
    ALL = ANY
    ADDR = ADDRESS
    NET = NETWORK
    SUBNET = NETWORK

class IPVersion(BaseEnum["IPVersion"], enum.IntEnum):
    ANY = 46
    V4 = 4
    V6 = 6
    ALL = ANY

class IPScope(BaseEnum["IPScope"], enum.StrEnum):
    ANY = enum.auto()
    PRIVATE = enum.auto()
    GLOBAL = enum.auto()
    ALL = ANY
    PUBLIC = GLOBAL
    PUB = GLOBAL
    PRI = PRIVATE