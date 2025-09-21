from cerberus import Validator as BaseValidator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from typing import Any, Optional, Dict

class Validator(BaseValidator):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def validate(self, document, schema=None, update=False, normalize=True):
        ...
    
    def normalized(self, document, schema=None, always_return_document=False):
        ...

    errors: list
    _error: Any

    def _validate_path_exists(self, constraint, field, value):
        """{'type': 'boolean'}"""
        if constraint is True and not Validate.path_exists(value):
            self._error(field, f"Must be an [{value}] existing path")
        elif constraint is False and Validate.path_exists(value):
            self._error(field, f"Must be a [{value}] missing path")
    
    def _validate_file_exists(self, constraint, field, value):
        """{'type': 'boolean'}"""
        if constraint is True and not Validate.file_exists(value):
            self._error(field, f"Must be an [{value}] existing file")
        elif constraint is False and Validate.file_exists(value):
            self._error(field, f"Must be a [{value}] missing file")
    
    def _validate_dir_exists(self, constraint, field, value):
        """{'type': 'boolean'}"""
        if constraint is True and not Validate.dir_exists(value):
            self._error(field, f"Must be an [{value}] existing directory")
        elif constraint is False and Validate.dir_exists(value):
            self._error(field, f"Must be a [{value}] missing directory")
