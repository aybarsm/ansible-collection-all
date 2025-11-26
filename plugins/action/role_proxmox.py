from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Proxmox.make(self._task.args.copy(), task_vars, self) #type: ignore
        
        return action.get_result()
