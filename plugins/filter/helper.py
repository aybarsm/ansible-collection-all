from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
import sys

def sys_path(data):
    return {'response': {'sys_path': sys.path}}

class FilterModule(object):
    def filters(self):        
        return {
            'top_level_dirs': Filter.top_level_dirs,
            'sys_path': sys_path,
        }