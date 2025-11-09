from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.pdns import Pdns

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Pdns(self._task.args.copy(), task_vars, self) #type: ignore

        return action.get_result()
