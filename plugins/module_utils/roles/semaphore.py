### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.utils import Utils
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    dp, filled, blank, data_get, data_set, data_unset, data_combine, sentinel
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Semaphore(Role):
    combine: dict[str, t.Any] = {}

    def resolve_pipx(self) -> None:
        user_ = str(self.get_host_var('semaphore__.process.user.name', ''))
        pipx = dict(self.get_host_var('semaphore__.role.pipx', {}))
        
        ansible = dict(pipx.get('ansible', {}))
        data_set(ansible, '_module.become', True)
        if not ansible.get('global', False):
            data_set(ansible, '_module.become_user', user_)
        else:
            data_unset(ansible, '_module.become_user')
        
        additional = list(pipx.get('additional', []))
        if filled(additional):
            for idx in range(0, len(additional)):
                key_ = f'[{str(idx)}].'
                data_set(additional, dp(key_, '_module.become'), True)
                if not data_get(additional, dp(key_, 'global'), False):
                    data_set(additional, dp(key_, '_module.become_user'), user_)
                else:
                    data_unset(additional, dp(key_, '_module.become_user'))

        self.ret = {'pkg_mgr': {'pipx': [ansible] + additional}}

    def resolve_deploy_vars(self) -> None:
        self.combine = {}
        self.ret = dict(self.get_host_var('semaphore__', {}))

        self.__resolve_config_process()
        self.__resolve_meta_paths()
        self.__resolve_meta_facts()

        self.ret = data_combine(self.combine, self.ret, recursive=True)
    
    def __resolve_config_process(self) -> None:
        user_ = data_get(self.ret, 'process.user.name')
        group_ = data_get(self.ret, 'process.group.name')
        data_set(self.combine, 'config.process.user', user_)
        data_set(self.combine, 'config.process.uid', self.get_host_var(f'auth__getent_user.{user_}.uid'))
        data_set(self.combine, 'config.process.gid', self.get_host_var(f'auth__getent_group.{group_}.gid'))
    
    def __resolve_meta_paths(self) -> None:
        data_set(self.combine, '_meta.actions.install_semaphore', False)
        find_bin = dict(self.get_host_var('semaphore__find_bin', {}))
        is_found = not Validate.task_cmd_failed(find_bin)

        if is_found:
            data_set(self.combine, '_meta.paths.bin', str(find_bin.get('stdout')).strip())
        else:
            data_set(self.combine, '_meta.actions.install_semaphore', True)

        user_ = data_get(self.ret, 'process.user.name')
        home_ = self.get_host_var(f'auth__getent_user.{user_}.home')
        
    def __resolve_meta_facts(self) -> None:
        arch = self.get_host_var('ansible_facts.architecture', sentinel().UNSET)
        ver = self.get_host_var('semaphore__.role.version', '')

        self.err_if(
           blank(arch),
            f'ansible_facts.architecture is blank for {self.host}',
        )
        self.err_if(
           blank(ver),
            f'semaphore__role.version is blank for {self.host}',
        )

        arch = Utils.architecture(arch)
        filename = f'semaphore_{ver}_linux_{arch['apt']}.deb'
        data_set(self.combine, '_meta.arch', arch)
        data_set(
            self.combine, 
            '_meta.semaphore_deb_filename', 
            filename
        )
        data_set(
            self.combine, 
            '_meta.url.semaphore_deb', 
            f'https://github.com/semaphoreui/semaphore/releases/download/v{ver}/{filename}'
        )
        data_set(
            self.combine, 
            '_meta.url.semaphore_deb_checksum', 
            f'https://github.com/semaphoreui/semaphore/releases/download/v{ver}/semaphore_{ver}_checksums.txt'
        )
        