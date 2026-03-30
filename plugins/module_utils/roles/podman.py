### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils._app.conf import CONF
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, data_get, data_set, is_enumeratable, data_uniq, 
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
        zfs_bin = str(self.get_host_var('podman__find_zfs_bin.stdout', '')).strip()
        data_set(self.ret, '_meta.paths.zfs_bin', zfs_bin)

        self.__resolve_deploy_rootless()
    
    def __resolve_deploy_rootless(self) -> None:
        for user in data_get(self.ret, '_meta.rootless.users', []):
            path_user_home = str(self.get_host_var(f'auth__.getent.user.{user}.home', ''))
            if blank(path_user_home):
                continue
            
            for dpath, fspath in dict(CONF['podman']['rootless']['paths']).items():
                data_set(
                    self.ret, 
                    f'rootless.users.{user}.{dpath}',
                    Convert.to_fs_path(path_user_home, fspath, no_blank=True),
                )