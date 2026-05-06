### BEGIN: Imports
import typing as t
import os.path, psutil
from ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.podman import CONF
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, filled, dump, 
    data_get, data_set, is_enumeratable, data_uniq, data_has, data_blank, 
    data_filled, from_ts, diag, 
)
from multiprocessing import Process
from multiprocessing import current_process, parent_process
from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_memory import CacheMemory
from ansible.utils.multiprocessing import context as AnsibleContext
from multiprocessing.context import ForkContext
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(Role):
    def get_ret(self) -> dict:
        self.execute_op()
        self.ret = dict(sentinel().get_storage())
        data_set(self.ret, '_meta.op', self.get_op())
        return self.ret
        # return self.ret
        # cache = CacheMemory()
        # return cache._read_dict()
        # cache = Cache()

        # return cache.all()
        # return {'ok': 'ok'}
    
    # def __push_exec_op(self, cache: dict[str, t.Any]) -> None:
    #     execs: list[dict] = data_get(cache, 'execs', [])
    #     execs.append({
    #         'op': self.get_op(),
    #         'host': self.host,
    #         'fs': from_ts('long'),
    #     })
    #     data_set(cache, 'execs', execs)
    #     self.ret = cache.copy()
    #     dump({
    #         'cache': cache,
    #     })

    def __push_exec(self) -> None:
        cache = sentinel().get_storage()
        execs: list[dict] = data_get(cache, 'execs', [])
        exec_item = {
            'op': self.get_op(),
            'host': self.host,
            'fs': from_ts(None, 'long'),
        }
        execs.append(exec_item)
        data_set(cache, 'execs', execs)
        sentinel().set_storage(cache)
        dump(exec_item)

        # p = AnsibleContext.Process(target=self.__push_exec_op, args=(self.ret,))
        # p.start()
        # p.join()
        # self.ret['execs'] = {
        #     'mp_context': {
        #         'type_module': type(mp_context).__module__,
        #         'type_name': type(mp_context).__name__,
        #     },
        #     'p': {
        #         'type_module': type(p).__module__,
        #         'type_name': type(p).__name__,
        #     },
        # }
        # cache = CacheMemory()
        
        # execs: list[dict] = cache.get('execs', [])
        # execs.append({
        #     'op': self.get_op(),
        #     'host': self.host,
        #     'fs': from_ts('long'),
        # })
        # cache.set('execs', execs)
    
    def init(self) -> None:
        self.__push_exec()
    
    def init_1(self) -> None:
        self.__push_exec()
    
    def init_2(self) -> None:
        self.__push_exec()

    # def init(self) -> None:
        # self.cache.combine('', super().build_role_vars())
        # self.__resolve_zfs_eligibility()
        # self.__resolve_rootless_users()
    
    def __resolve_zfs_eligibility(self) -> None:
        is_eligible = self.cache.filled(
            'rootless.zfs.pool.name', 
            'rootless.zfs.zone.name', 
            'rootless.zfs.users'
        )
        self.cache.set('_meta.rootless.zfs_enabled', is_eligible)
        
    def __resolve_rootless_users(self) -> None:
        ret = list(self.cache.get('rootless.users', {}).keys())
        
        if self.cache.get('_meta.rootless.zfs_enabled') == True:
            ret.extend(self.cache.get('rootless.zfs.users', []))
        
        self.cache.set('_meta.rootless.users', ret)
    
    def resolve_deploy(self) -> None:
        if not self.cache.get('_meta.op.init') != True:
            self.init()
        
        self.__resolve_deploy_zfs_bin()
        self.__resolve_deploy_rootless()
    
    def __resolve_deploy_zfs_bin(self) -> None:
        if not self.cache.get('_meta.rootless.zfs_enabled'):
            return

        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        self.cache.set('_meta.paths.zfs.bin', zfs_bin)
    
    def __resolve_deploy_rootless(self) -> None:
        rootless_users = self.cache.get('_meta.rootless.users', [])
        if blank(rootless_users):
            return

        getents = self.build_getents()

        if blank(getents['user']) or blank(getents['group']):
            return

        for user in rootless_users:
            getent: dict[str, dict] = {
                'user': dict(getents['user'].get(user, {})),
                'group': {},
            }
            
            if filled(getent['user']):
                for grp in getents['group'].values():
                    if grp['gid'] == getent['user']['gid']:
                        getent['group'] = grp.copy()
                        break
            
            self.cache.set(f'rootless.users.{user}.getent', getent)

            if data_blank(getent, 'user', 'group'):
                continue
            
            fs_defaults = {
                'owner': user,
                'group': getent['group']['name'],
                '_module': {
                    'become': True,
                },
            }

            path_user_home = Convert.to_fs_path(getent['user']['home'], no_blank=True)
            self.cache.set(f'rootless.users.{user}.paths.home', path_user_home)
            
            for dpath, fspath in CONF['rootless']['paths'].items():
                fspath = Convert.to_fs_path(path_user_home, fspath, no_blank=True)
                
                self.cache.set(f'rootless.users.{user}.paths.{dpath}', fspath)
                
                fs_entry = {
                    'path': fspath,
                    'state': 'directory',
                    'recursive': True,
                    'mode': '0755',
                }

                fs_entry = data_combine(fs_defaults, fs_entry, recursive=True)
                self.cache.push('_meta.actions.fs__file', fs_entry)
            
            path_config_base = self.cache.get(f'rootless.users.{user}.paths.config.containers.base', '')
            for cfg_key_, cfg_entry_ in self.cache.get('config', {}).items():
                cfg_entry = pydash.clone_deep(cfg_entry_) if filled(cfg_entry_) else {}
                cfg_entry_user = pydash.clone_deep(self.cache.get(f'rootless.users.{user}.{cfg_key_}', {}))
                
                self.cache.push(f'_meta.actions_debug', {
                    'cfg_key_': cfg_key_,
                })
                
                if isinstance(cfg_entry, t.Mapping) and isinstance(cfg_entry_user, t.Mapping):
                    cfg_entry = data_combine(cfg_entry, cfg_entry_user, recursive=True)
                
                if not isinstance(cfg_entry, t.Mapping) or data_blank(cfg_entry, 'src', 'dest', 'content'):
                    continue

                src = str(cfg_entry['src']).strip()
                dest = str(cfg_entry['dest']).strip()
                filename = os.path.basename(dest)
                action_target = 'fs__' + ('template' if src.endswith('.j2') else 'copy')
                dest = Convert.to_fs_path(path_config_base, filename, no_blank=True)

                fs_entry = {
                    'src': src,
                    'dest': dest,
                    'mode': '0655',
                    '_content': cfg_entry.get('content', 'NANANA'),
                    '_any_blank': data_blank(cfg_entry, 'src', 'dest', 'content'),
                }

                fs_entry = data_combine(fs_defaults, fs_entry, recursive=True)
                self.cache.push(f'_meta.actions.{action_target}', fs_entry)