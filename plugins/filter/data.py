from __future__ import annotations
### BEGIN: Imports
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
        
        return {
            'combine': Data.combine,
            'filled_or': Data.filled_or,
            'data_omit': Data.omit,
            'data_pick': Data.pick,
        }