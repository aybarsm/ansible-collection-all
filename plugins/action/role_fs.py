from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.fs import Fs

class ActionModule(ActionBase):
    _shared_cache = {}

    def run(self, tmp=None, task_vars={}):
        # super(ActionModule, self).run(tmp, task_vars)
        
        if 'fs' not in self._shared_cache:
            self._shared_cache['fs'] = Fs(self, task_vars)
            fs = self._shared_cache['fs']
        else:
            fs = self._shared_cache['fs']
            fs.set_op(self, task_vars)

        ret = {}
        
        if fs.is_op('actions'):
            ret = {'actions': fs.actions()}
        elif fs.is_op('post_test'):
            ret = {'entry': fs.post_test()}
        # else:
        #     ret = {'host': fs.host()}
        
        # ret = {}

        return {'response': ret}
