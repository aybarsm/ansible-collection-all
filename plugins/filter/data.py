### BEGIN: Imports
from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.app import App
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        return {
            'get': App.Data.get,
        }