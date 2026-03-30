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
    __auth: dict[str, t.Any] = {}

    def __resolve_ret(self) -> None:
        self.ret = data_combine(self.ret, self.combine, recursive=True)
    
    def init(self) -> None:
        super().init()
    
        data_set(self.combine, '_meta.rootless.users', self.__build_rootless_users())
        self.__resolve_ret()
    
    def __build_rootless_users(self) -> list[str]:
        ret = list(dict(data_get(self.ret, 'rootless.users', {})).keys())
        ret.extend(list(data_get(self.ret, 'rootless.zfs.users', [])))

        return data_uniq(ret)
    
    def resolve_deploy(self) -> None:
        self.__resolve_deploy_zfs_bin()
        self.__resolve_deploy_rootless()

        self.__resolve_ret()
    
    def __resolve_deploy_zfs_bin(self) -> None:
        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        data_set(self.combine, '_meta.paths.zfs.bin', zfs_bin)
    
    def __resolve_deploy_rootless(self) -> None:
        getents = self.build_getents()

        if blank(getents['user']) or blank(getents['group']):
            return
        
        podman_config = dict(data_get(self.ret, 'config', {}))
        fs_actions: dict[str, list] = data_combine({'file': [], 'copy': [], 'template': []}, dict(data_get(self.ret, '_meta.actions.fs', {})))

        for user in self.__build_rootless_users():
            getent: dict[str, dict] = {
                'user': dict(getents['user'].get(user, {})),
                'group': {},
            }
            
            if filled(getent['user']):
                for grp in getents['group'].values():
                    if grp['gid'] == getent['user']['gid']:
                        getent['group'] = grp.copy()
                        break
        
            data_set(self.combine, f'rootless.users.{user}.getent', getent)

            if data_blank(getent, 'user', 'group'):
                continue
            
            fs_defaults = {
                'owner': user,
                'group': getent['group']['name'],
                '_module': {
                    'become': True,
                },
            }

            data_set(
                self.combine, 
                f'rootless.users.{user}.paths.home',
                Convert.to_fs_path(getent['user']['home'], no_blank=True),
            )
            
            path_config_base = None
            for dpath, fspath in dict(CONF['rootless']['paths']).items():
                path = Convert.to_fs_path(getent['user']['home'], fspath, no_blank=True)
                
                data_set(
                    self.combine, 
                    f'rootless.users.{user}.paths.{dpath}',
                    path,
                )
                
                fs_entry = {
                    'path': path,
                    'state': 'directory',
                    'recursive': 'true',
                    'mode': '0755',
                }

                self._push_action('fs.file', data_combine(fs_defaults, fs_entry, recursive=True))
            
            data_set(self.combine, f'_meta.users.{user}.path_config_base', path_config_base)
            # for name, entry in podman_config.items():
            #     user_entry = dict(data_get(self.ret, f'rootless.users.{name}', {}))
            #     entry = dict(data_combine(entry, user_entry, recursive=True))

            #     if data_blank(entry, 'src', 'dest', 'content'):
            #         continue
                
            #     src = str(entry['src']).strip()
            #     dest = str(entry['dest']).strip()
            #     filename = os.path.basename(dest)
            #     action_target = 'template' if src.endswith('.j2') else 'copy'
            #     dest = Convert.to_fs_path(path_config_base, filename, no_blank=True)
                
            #     fs_entry = {
            #         'src': src,
            #         'dest': dest,
            #         'mode': '0655',
            #     }

            #     fs_actions[action_target].append(data_combine(fs_defaults, fs_entry, recursive=True))

        #     # for dpath, fspath in dict(CONF['podman']['rootless']['files']).items():
        #     #     path = Str.before_last(dpath, '.') + '.base'
        #     #     path = str(data_get(self.ret, f'rootless.users.{user}.paths.{path}', ''))
        #     #     path = Convert.to_fs_path(path, fspath, no_blank=True)

        #     #     pydash.push(
        #     #         fs_actions['file'],
        #     #         data_combine(fs_defaults, {
        #     #             'dst': path,
        #     #             'mode': '0655',
        #     #         }, recursive=True)
        #     #     )

        # data_set(self.combine, '_meta.actions.fs', fs_actions)