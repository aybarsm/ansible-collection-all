### BEGIN: Imports
import typing as t
import os.path
from ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.podman import CONF
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role, RoleVarConfig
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
    
    def init(self) -> None:
        self.combine = {}
        super().init()
    
        self.__resolve_rootless_users()
    
    def __resolve_rootless_users(self) -> None:
        podman_users = list(dict(data_get(self.ret, 'rootless.users', {})).keys())
        podman_users.extend(list(data_get(self.ret, 'rootless.zfs.users', [])))
        
        data_set(self.ret, '_meta.rootless.users', data_uniq(podman_users))
    
    def resolve_deploy(self) -> None:
        from ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.auth import CONF as AUTH_CONF
        self.__auth = self.build_role_vars(AUTH_CONF['vars'], role='auth')
        self.__resolve_deploy_zfs_bin()
        self.__resolve_deploy_rootless()
    
    def __resolve_deploy_zfs_bin(self) -> None:
        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        data_set(self.ret, '_meta.paths.zfs.bin', zfs_bin)
    
    def __resolve_deploy_rootless(self) -> None:
        auth__ = dict(self.get_host_var(f'auth__', {}, strict=True))
        dump({
            'auth__': data_get(self.vars, f'hostvars.{self.host}.auth__', 'NAAA'),
            'auth__.get_host_var': auth__,
            # 'hostvars_keys': list(sorted(dict(self.vars['hostvars'][self.host]).keys())),
            # 'getent_config': getent_config,
        }, expand_all=True)

        # podman_config = dict(data_get(self.ret, 'config', {}))
        # fs_actions: dict[str, list] = data_combine({'file': [], 'copy': [], 'template': []}, data_get(self.ret, '_meta.actions.fs', {}))
        
        # getent_config = dict(self.get_host_var(f'auth__.config.getent', {}, strict=True))
        # auth__ = dict(self.get_host_var(f'auth__', {}))
        # auth__ =dict(data_get(self.vars, f'hostvars.{self.host}.auth__', {}))
        # getent_user: dict[str, dict] = dict(self.get_host_var(f'auth__.getent.user', {}, strict=True))
        # getent_group: dict[str, dict] = dict(self.get_host_var(f'auth__.getent.group', {}, strict=True))

        # for user in data_get(self.ret, '_meta.rootless.users', []):
        #     getent = {
        #         'user': getent_user.get(user, {}),
        #         'group': {},
        #     }
            
        #     if filled(getent['user']):
        #         for grp in getent_group.values():
        #             if grp['gid'] == getent['user']['gid']:
        #                 getent['group'] = grp.copy()
        #                 break
        
        #     data_set(self.ret, f'rootless.users.{user}.getent', getent)

        #     if blank(getent['user']) or blank(getent['group']):
        #         continue
            
        #     fs_defaults = {
        #         'owner': user,
        #         'group': getent_group['name'],
        #         '_module': {
        #             'become': True,
        #         },
        #     }

        #     data_set(
        #         self.ret, 
        #         f'rootless.users.{user}.paths.home',
        #         Convert.to_fs_path(getent['user']['home'], no_blank=True),
        #     )
            
        #     for dpath, fspath in dict(CONF['rootless']['paths']).items():
        #         path = Convert.to_fs_path(getent['user']['home'], fspath, no_blank=True)
        #         data_set(
        #             self.ret, 
        #             f'rootless.users.{user}.paths.{dpath}',
        #             path,
        #         )
        #         pydash.push(
        #             fs_actions['file'],
        #             data_combine(fs_defaults, {
        #                 'path': path,
        #                 'state': 'directory',
        #                 'recursive': 'true',
        #                 'mode': '0755',
        #             }, recursive=True)
        #         )
            
        #     config_base = str(data_get(self.ret, f'rootless.users.{user}.paths.config.base', ''))
        #     for name, entry in podman_config.items():
        #         if data_blank(entry, 'src', 'dst', 'content'):
        #             continue
                
        #         src = str(entry['src']).strip()
        #         dst = str(entry['dst']).strip()
        #         filename = os.path.basename(dst)
        #         target = 'template' if src.endswith('.j2') else 'copy'
        #         path = Convert.to_fs_path(config_base, filename, no_blank=True)

        #         pydash.push(
        #             fs_actions[target],
        #             data_combine(fs_defaults, {
        #                 'src': src,
        #                 'dst': path,
        #                 'mode': '0655',
        #             }, recursive=True)
        #         )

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

        # data_set(self.ret, '_meta.actions.fs', fs_actions)