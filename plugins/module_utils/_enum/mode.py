### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
   t, enum,
)
from ansible_collections.aybarsm.all.plugins.module_utils.support.enum import BaseEnum
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ModeMatch(BaseEnum["ModeMatch"], enum.StrEnum):
    ALL = enum.auto()
    ANY = enum.auto()

    def early(self, result: bool) -> t.Optional[bool]:
        if result == True and self == ModeMatch.ANY:
            return True
        elif result == False and self == ModeMatch.ALL:
            return False
        
        return None
    
    def final(self) -> bool:
        return False if self == ModeMatch.ANY else True