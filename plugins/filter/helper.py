from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

class FilterModule(object):
    def filters(self):        
        return {
            'top_level_dirs': Filter.top_level_dirs,
        }