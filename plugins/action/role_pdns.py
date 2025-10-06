from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.pdns import Pdns

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Pdns(self._task.args.copy(), task_vars) #type: ignore
        ret = {}

        if action.is_op('actions'):
            ret = action.actions(self)
        # elif action.is_op('post_test'):
        #     ret = action.post_test()
        # elif action.is_op('handlers'):
        #     ret = action.handlers()

        return {'response': ret}
