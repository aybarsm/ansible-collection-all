from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.docker import Docker

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Docker(self._task.args.copy(), task_vars) #type: ignore
        ret = []
        
        if action.is_op('actions'):
            ret = action.actions()

        return {'result': ret}
