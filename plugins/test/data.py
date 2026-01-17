### BEGIN: Imports
from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.app import App
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class TestModule(object):
    def tests(self):
        return {            
            'filled': App.Validate.filled,
        }