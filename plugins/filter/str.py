from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str

class FilterModule(object):
    def filters(self):        
        return {
            'str_cli': Str.to_cli,
            'str_tokenize': Str.to_tokens,
            'str_wrap': Str.wrap,
        }