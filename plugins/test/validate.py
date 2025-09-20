from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate

class TestModule(object):
    def tests(self):
        return {
            'blank': Validate.blank,
            'filled': Validate.filled,
            'path_exists': Validate.path_exists,
            'file_exists': Validate.file_exists,
            'dir_exists': Validate.dir_exists,
            'filled_type': lambda data, type: Validate.filled(data) and Validate.is_type_of(data, type),
        }