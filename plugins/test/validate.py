### BEGIN: Imports
from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class TestModule(object):
    def tests(self):
        return {
            'blank': Validate.blank,
            'filled': Validate.filled,
            'truthy': Validate.truthy,
            'falsy': Validate.falsy,
        }