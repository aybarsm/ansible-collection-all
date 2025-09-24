from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data

class FilterModule(object):
    def filters(self):        
        return {
            'only_with': Data.only_with,
            'all_except': Data.all_except,
            'combine_match': Filter.combine_match,
            'combine_reverse': Filter.combine_reverse,
            'dq': Data.query,
            'dg': Data.get,
            'data_get': Data.get,
            'to_querystring': Filter.to_querystring,
            'to_iterable': Filter.to_iterable,
            'to_safe_json': Filter.to_safe_json,
            'to_lofs': Filter.to_list_dicts,
        }