from __future__ import annotations
### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        return {
            'combine': Data.combine,
        }