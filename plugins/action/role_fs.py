from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.fs import Fs

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        fs = Fs(self._task.args.copy(), task_vars) #type: ignore
        ret = {}

        if fs.is_op('actions'):
            ret = fs.actions()
        elif fs.is_op('post_test'):
            ret = fs.post_test()
        elif fs.is_op('handlers'):
            ret = fs.handlers()

        return {'response': ret}
