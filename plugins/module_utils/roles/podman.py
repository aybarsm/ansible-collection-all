### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils._app.conf import CONF
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, filled, 
    data_get, data_set, is_enumeratable, data_uniq, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Podman(Role):

    def init(self) -> None:
        self.combine = {}
        super().init()
    
        self.__resolve_rootless_users()
    
    def __resolve_rootless_users(self) -> None:
        podman_users = list(dict(data_get(self.ret, 'rootless.users', {})).keys())
        podman_users.extend(list(data_get(self.ret, 'rootless.zfs.users', [])))
        
        data_set(self.ret, '_meta.rootless.users', data_uniq(podman_users))
    
    def resolve_deploy(self) -> None:
        self.__resolve_deploy_zfs_bin()
        self.__resolve_deploy_rootless()
    
    def __resolve_deploy_zfs_bin(self) -> None:
        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        data_set(self.ret, '_meta.paths.zfs.bin', zfs_bin)
    
    def __resolve_deploy_rootless(self) -> None:
        for user in data_get(self.ret, '_meta.rootless.users', []):

            getent_user = dict(self.get_host_var(f'auth__.getent.user.{user}', {}))
            data_set(self.ret, f'rootless.users.{user}.getent.user', getent_user)
            
            getent_group = {}
            if filled(getent_user):
                for grp in dict(self.get_host_var(f'auth__.getent.group', {})).values():
                    if grp['gid'] == getent_user['gid']:
                        getent_group = grp.copy()
                        break
        
            data_set(self.ret, f'rootless.users.{user}.getent.group', getent_group)

            if blank(getent_user) or blank(getent_group):
                continue
            
            fs_actions = data_combine({'file': [], 'copy': [], 'template': []}, data_get(self.ret, '_meta.actions.fs', {}))
            fs_defaults = {
                'owner': user,
                'group': getent_group['name'],
                '_module': {
                    'become': True,
                },
            }

            data_set(
                self.ret, 
                f'rootless.users.{user}.paths.home',
                Convert.to_fs_path(getent_user['home'], no_blank=True),
            )
            
            for dpath, fspath in dict(CONF['podman']['rootless']['paths']).items():
                path = Convert.to_fs_path(getent_user['home'], fspath, no_blank=True)
                data_set(
                    self.ret, 
                    f'rootless.users.{user}.paths.{dpath}',
                    path,
                )

                
            
            for dpath, fspath in dict(CONF['podman']['rootless']['files']).items():
                dpath_base = Str.before_last(dpath, '.') + '.base'
                dpath_base = str(data_get(self.ret, f'rootless.users.{user}.paths.{dpath_base}', ''))

                data_set(
                    self.ret, 
                    f'rootless.users.{user}.files.{dpath}',
                    {
                        'dst': Convert.to_fs_path(dpath_base, fspath, no_blank=True),
                        'owner': user,
                        'group': getent_group['name'],
                    }
                )
