from __future__ import annotations
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Helper

class FilterModule(object):
    def filters(self):        
        return {
            'placeholder': Helper.placeholder
        }