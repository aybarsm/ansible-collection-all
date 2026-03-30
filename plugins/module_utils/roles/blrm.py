### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    data_set,
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Blrm(Role):
    def init(self) -> None:
        super().init()
        
        self.ret['play'] = self.get_play_vars()
        # data_set(self.ret, 'play', self.get_play_vars())