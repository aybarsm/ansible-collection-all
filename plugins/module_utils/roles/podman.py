### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, data_get, data_set, is_enumeratable, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(Role):
    def resolve_deploy_vars(self) -> None:
        data_set(self.ret, '_meta.play_vars', self.get_play_vars())
        