### BEGIN: Imports
from __future__ import annotations
import typing as t
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class TestModule(object):
    def tests(self):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        return {
            'blank': Validate.blank,
            'filled': Validate.filled,
            'truthy': Validate.truthy,
            'falsy': Validate.falsy,
            'task_cmd_changed': Validate.task_cmd_changed,
            'task_cmd_failed': Validate.task_cmd_failed,
            'contains': Validate.contains,
            'iterable': lambda data: isinstance(data, t.Iterable),
            'mapping': lambda data: isinstance(data, t.Mapping),
            'enumeratable': Validate.enumeratable,
            'bool': lambda data: data == True or data == False
        }