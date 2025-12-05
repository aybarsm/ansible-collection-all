### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.action import ActionBase
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Proxmox.make(self._task.args.copy(), task_vars, self) #type: ignore
        
        return action.get_result()
