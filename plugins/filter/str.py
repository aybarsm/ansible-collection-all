from __future__ import annotations
### BEGIN: Imports
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
        
        return {
            'lines': Str.lines,
            'whitespaces': Str.whitespaces,
        }