### BEGIN: Imports
from __future__ import annotations
import typing as t
# import xxhash, pathlib, tempfile
from ansible.plugins.action import ActionBase
from ansible import constants as C
# from ansible_collections.aybarsm.all.plugins.module_utils._app.cache import Cache
from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_file import Cache
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    from_ts, sentinel, 
)
from ansible.plugins.callback import CallbackBase
from ansible.plugins.cache.jsonfile import CacheModule as AnsibleCacheJsonfile
# from multiprocessing import shared_memory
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
        # cache = role.get_ansible_cache('jsonfile')
        # cache = Cache()
        # current: list[dict] = cache.get('execs', [])
        # current.append({
        #     'host': role.host,
        #     'op': role.get_op(),
        #     'ts': from_ts(None, 'long'),
        # })
        # cache.set('execs', current)

        # cache = role.get_ansible_cache('aybarsm.all.app')
        # exec_ts = str(from_ts(None, 'long'))
        # cache_key = xxhash.xxh128_hexdigest(exec_ts)
        # cache.set(cache_key, {cache_key: {
        #     'op': role.get_op(),
        #     'ts': exec_ts,
        # }})
        # cache_var = f'role_{role.role.name}'
        # current: dict[str, t.Any] = cache.get(cache_var) if cache.contains(cache_var) else {'exec': []}
        # current['exec'].append({
        #     'op': role.get_op(),
        #     'ts': from_ts(None, 'long'),
        # })
        # cache.set('exec', current)
        
        # role.ret['local_tmp'] = str(role._template_raw("lookup('ansible.builtin.config', 'DEFAULT_LOCAL_TMP', on_missing='skip')")).strip()
        # dir = C.DEFAULT_LOCAL_TMP
        # res = pathlib.Path(dir).mkdir(parents=True, exist_ok=True)
        return {'result': {
            # 'ok': 'OK'
            # 'callback_keys': list(CallbackBase._v2_v1_method_map.keys()),
            # 'dir': dir,
            # 'res': res,
            # 'tempdir': tempfile.gettempdir(),
            # 'cache_path': sentinel().cache_path,
            # 'cache': cache.data,
            # 'cache_path': str(cache.path.absolute()),
            # 'keys': list(cache.keys()),
            # 'cache': cache.get(cache_var),
            'LOCAL_TMP': C.DEFAULT_LOCAL_TMP, #type: ignore[assignment]
            # 'CACHE_PLUGIN': C.CACHE_PLUGIN,
        }}
        # return role.get_result()