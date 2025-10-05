from __future__ import annotations
from typing import Optional
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Helper, PlayCache

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        cache: Optional[PlayCache] = PlayCache.make(task_vars) #type: ignore
        
        if cache:
            current = cache.get('comolokko', 0)
            cache.set('comolokko', (current + 1))
        else:
            current = None

        ret = {
            'response': {
                'cache_file': cache.file() if cache else None,
                'cache_init': cache == None,
                'current': current,
                'cache': cache.get() if cache else None,
                # 'keys_locals': keys_locals,
                # 'local_keys': list(locals().keys()),
                # 'env': dict(os.environ),
                # 'module': os.getpid(),
                # 'retrieved': task_vars.get('test_me', 'N/A'),
                # 'env': os.environ.get('AYBARSM_ENV', 'N/A'),
            }
        }
        return ret