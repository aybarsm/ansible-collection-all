### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   enum, inspect, 
   App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.enum import BaseEnum
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class CallableParameterKind(BaseEnum["CallableParameterKind"], enum.Enum):
    ANY = inspect.Parameter.POSITIONAL_OR_KEYWORD
    POS = inspect.Parameter.POSITIONAL_ONLY
    KEY = inspect.Parameter.KEYWORD_ONLY
    EMPTY = inspect.Parameter.empty
    ARGS = inspect.Parameter.VAR_POSITIONAL
    KWARGS = inspect._ParameterKind.VAR_KEYWORD