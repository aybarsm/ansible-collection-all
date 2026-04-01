### BEGIN: Imports
from __future__ import annotations
import typing as t
import psutil, os, datetime
from ansible.plugins.action import ActionBase
from ansible.plugins.cache import cache_loader, CachePluginAdjudicator
from ansible.plugins.cache.memory import CacheModule as CacheMemory
from ansible.plugins.cache.jsonfile import CacheModule as CacheJsonFile
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    blank, from_ts, sentinel, data_get, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars: t.Optional[dict[str, t.Any]] = None):
        super(ActionModule, self).run(tmp, task_vars)

        from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
        
        role = Role.make(
            args = self._task.args.copy(),
            vars = (task_vars.copy() if task_vars else {}),
            module = self,
        )
        
        # cache = CachePluginAdjudicator()
        # current: dict[str, t.Any] = cache.get('aybarsm.all.podman', {'ops': []})
        # current['ops'].append({
        #     'op': role.get_op(),
        #     'ts': from_ts(None, 'long'),
        # })
        # cache.update('aybarsm.all.podman', current)
        # # cache['aybarsm.all.podman'] = current
        # cache.set_cache()

        # cache: CacheMemory = role.get_ansible_cache() #type: ignore[assignment]
        # cache.set_cache()
        # cache._persistent = True
        # current = None

        # if cache.contains('comolokko'):
        #     current = cache.get('comolokko')
        # else:
        #     cache.set('comolokko', {'op': role.get_op()})
        
        # p = 
        # created = datetime.datetime.fromtimestamp(psutil.Process(os.getppid()).create_time(), tz=datetime.timezone.utc)

        ret = {
            'result': {
                'sentinel': {
                    # 'play_hash': sentinel().play_hash(role.vars),
                    # 'created': from_ts(created, 'long'),
                    'sentinel_hash': sentinel().hash,
                    'from_ts_timestamp': from_ts(None, 'timestamp'),
                    # 'ansible_start_at': role.get_var('ansible_start_at', 'N/A'),
                    # 'ansible_date_time': role.get_var('ansible_date_time', 'N/A'),
                    # 'ansible_date_time.epoch': role.get_var('ansible_date_time.epoch', 'N/A'),
                    # '_play_ts': role.get_host_var('_play_ts', 'N/A'),
                    # '_play_ts': data_get(role.vars, f'hostvars.{role.host}._play_ts', data_get(role.vars, f'_play_ts')),
                    # 'pid': os.getpid(),
                    # 'ppid': os.getppid(),
                },
                # 'name': type(cache).__name__,
                # 'module': type(cache).__module__,
                # 'current': cache.get('aybarsm.all.podman', {}),
                # 'full': cache._cache,
            }
        }

        return ret
        
        # return role.get_result()