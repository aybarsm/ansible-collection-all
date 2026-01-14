### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t,
)
from ansible_collections.aybarsm.all.plugins.module_utils.roles.fs import Fs
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars: t.Mapping[t.Any, t.Any]={}):
        role = Fs(self._task.args.copy(), task_vars, self)
        
        return role.get_result()