### BEGIN: Imports
from __future__ import annotations
import typing as t
from ansible.plugins.action import ActionBase
# from multiprocessing import shared_memory
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars: t.Optional[dict[str, t.Any]] = None):
        super(ActionModule, self).run(tmp, task_vars)

        from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
        
        role = Role.make(
            args = self._task.args.copy(),
            vars = (task_vars.copy() if task_vars else {}),
            module = self,
        )
        
        return role.get_result()