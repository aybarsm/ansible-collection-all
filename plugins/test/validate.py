from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import validate as validator

class TestModule(object):
    def tests(self):
        return {
            'numeric': validator.strIsNumeric,
            'int': validator.strIsInt,
            'unsigned_int': validator.strIsUnsignedInt,
            'positive_int': validator.strIsUnsignedInt,
            'blank': validator.blank,
            'filled': lambda data: not validator.blank(data),
            'json': validator.strIsJson,
            'omitted': validator.isOmitted,
            'iterable': lambda data: validator.isIterable(data) or validator.isDict(data),
            'path_exists': validator.path_exists,
            'file_exists': validator.file_exists,
            'dir_exists': validator.dir_exists,
            'dict': validator.isDict,
        }