### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Blrm(Role):
    def init(self) -> None:
        self.ret['play'] = self.get_play_vars()