from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.handler import Handler

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        super(ActionModule, self).run(tmp, task_vars)
        
        action = Handler(self._task.args.copy(), task_vars)

        return {'response': {'actions': action.meta('actions', [])}}
