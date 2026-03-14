from __future__ import annotations
### BEGIN: Imports
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        
        return {
            'from_getent': Convert.from_getent,
            'to_lofs': Convert.to_lofs,
            'to_toml': Convert.to_toml,
            'to_list': Convert.to_list,
        }