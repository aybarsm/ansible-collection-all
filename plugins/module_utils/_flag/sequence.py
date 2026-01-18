### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   enum,
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.flag import BaseFlag
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FlagSequence(BaseFlag["FlagSequence"], enum.Flag):
    UNIQUE = enum.auto()
    SORTED = enum.auto()
    SORTED_REVERSE = enum.auto()
    SORT = SORTED
    SORT_REVERSE = SORTED_REVERSE