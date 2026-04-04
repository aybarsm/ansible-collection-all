### BEGIN: Imports
import typing as t
import os.path
from ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.podman import CONF
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, filled, dump, 
    data_get, data_set, is_enumeratable, data_uniq, data_has, data_blank, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(Role):
    def init(self) -> None:
        cache = self.build_role_vars()
        data_set(cache, '_meta.rootless.users', self.__build_rootless_users(cache))
        self.cache.set('', data_combine(self.combine, cache, recursive=True))
        
    @staticmethod
    def __build_rootless_users(role_vars: t.Mapping[str, t.Any]) -> list[str]:
        ret = list(data_get(role_vars, 'rootless.users', {}).keys())
        ret.extend(data_get(role_vars, 'rootless.zfs.users', []))
        
        return list(set(ret))
    
    def resolve_deploy(self) -> None:
        if not self.cache.get('_meta.op.init') != True:
            self.init()
        
        self.__resolve_deploy_zfs_bin()
        self.__resolve_deploy_rootless()
    
    def __resolve_deploy_zfs_bin(self) -> None:
        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        data_set(self.combine, '_meta.paths.zfs.bin', zfs_bin)
    
    def __resolve_deploy_rootless(self) -> None:
        getents = self.build_getents()
        dump(getents)

        if blank(getents['user']) or blank(getents['group']):
            return

    #     podman_config = data_get(self.ret, 'config', {})

    #     for user in data_get(self.ret, '_meta.rootless.users', []):
    #         getent: dict[str, dict] = {
    #             'user': dict(getents['user'].get(user, {})),
    #             'group': {},
    #         }
            
    #         if filled(getent['user']):
    #             for grp in getents['group'].values():
    #                 if grp['gid'] == getent['user']['gid']:
    #                     getent['group'] = grp.copy()
    #                     break
        
    #         data_set(self.combine, f'rootless.users.{user}.getent', getent)

    #         if data_blank(getent, 'user', 'group'):
    #             continue
            
    #         fs_defaults = {
    #             'owner': user,
    #             'group': getent['group']['name'],
    #             '_module': {
    #                 'become': True,
    #             },
    #         }

    #         path_user_home = Convert.to_fs_path(getent['user']['home'], no_blank=True)
    #         data_set(self.combine, f'rootless.users.{user}.paths.home', path_user_home)
            
    #         for dpath, fspath in CONF['rootless']['paths'].items():
    #             fspath = Convert.to_fs_path(path_user_home, fspath, no_blank=True)
                
    #             data_set(self.combine, f'rootless.users.{user}.paths.{dpath}', fspath)
                
    #             fs_entry = {
    #                 'path': fspath,
    #                 'state': 'directory',
    #                 'recursive': True,
    #                 'mode': '0755',
    #             }

    #             fs_entry = data_combine(fs_defaults, fs_entry, recursive=True)
    #             self._push_action('fs.file', fs_entry)
            
    #         path_config_base = data_get(self.combine, f'rootless.users.{user}.paths.config.containers.base', '')
    #         for cfg_key_, cfg_entry_ in podman_config.items():
    #             cfg_entry = pydash.clone_deep(cfg_entry_) if filled(cfg_entry_) else {}
    #             cfg_entry_user = pydash.clone_deep(data_get(self.ret, f'rootless.users.{user}.{cfg_key_}', {}))
                
    #             if isinstance(cfg_entry, t.Mapping) and isinstance(cfg_entry_user, t.Mapping):
    #                 cfg_entry = data_combine(cfg_entry, cfg_entry_user, recursive=True)
                
    #             if not isinstance(cfg_entry, t.Mapping) or data_blank(cfg_entry, 'src', 'dest', 'content'):
    #                 continue

    #             src = str(cfg_entry['src']).strip()
    #             dest = str(cfg_entry['dest']).strip()
    #             filename = os.path.basename(dest)
    #             action_target = 'template' if src.endswith('.j2') else 'copy'
    #             dest = Convert.to_fs_path(path_config_base, filename, no_blank=True)

    #             fs_entry = {
    #                 'src': src,
    #                 'dest': dest,
    #                 'mode': '0655',
    #                 '_content': cfg_entry.get('content', 'NANANA'),
    #                 '_any_blank': data_blank(cfg_entry, 'src', 'dest', 'content'),
    #             }

    #             fs_entry = data_combine(fs_defaults, fs_entry, recursive=True)
    #             self._push_action(f'fs.{action_target}', fs_entry)                