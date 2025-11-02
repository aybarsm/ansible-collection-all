from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.crypto import Crypto

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        role = Crypto(self._task.args.copy(), task_vars) #type: ignore
        
        return role.get_result(self)