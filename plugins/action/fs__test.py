from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        super(ActionModule, self).run(tmp, task_vars)
        
        fs = Fs(self._task.args.copy(), task_vars)

        return {'response': {'actions': fs.entries()}}
