### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Sentinel, Role, Convert, Validate, Data, Utils
from ansible_collections.aybarsm.all.plugins.module_utils.support.fluent import Fluent
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

def _dp(*key) -> str:
    return Convert.to_data_path(*key)

class Semaphore(Role):
    combine: dict[str, t.Any] = {}

    def resolve_pipx(self) -> None:
        user_ = str(self.get_host_var('semaphore__.process.user.name', ''))
        pipx = dict(self.get_host_var('semaphore__.role.pipx', {}))
        
        ansible = dict(pipx.get('ansible', {}))
        Data.set(ansible, '_module.become', True)
        if not ansible.get('global', False):
            Data.set(ansible, '_module.become_user', user_)
        else:
            Data.unset(ansible, '_module.become_user')
        
        additional = list(pipx.get('additional', []))
        if Validate.filled(additional):
            for idx in range(0, len(additional)):
                key_ = f'[{str(idx)}].'
                Data.set(additional, _dp(key_, '_module.become'), True)
                if not Data.get(additional, _dp(key_, 'global'), False):
                    Data.set(additional, _dp(key_, '_module.become_user'), user_)
                else:
                    Data.unset(additional, _dp(key_, '_module.become_user'))

        self.ret = {'pkg_mgr': {'pipx': [ansible] + additional}}

    def resolve_deploy_vars(self) -> None:
        self.combine = {}
        self.ret = dict(self.get_host_var('semaphore__', {}))

        self.__resolve_config_process()
        self.__resolve_meta_paths()
        self.__resolve_meta_facts()

        self.ret = Data.combine(self.combine, self.ret, recursive=True)
    
    def __resolve_config_process(self) -> None:
        user_ = Data.get(self.ret, 'process.user.name')
        group_ = Data.get(self.ret, 'process.group.name')
        Data.set(self.combine, 'config.process.user', user_)
        Data.set(self.combine, 'config.process.uid', self.get_host_var(f'auth__getent_user.{user_}.uid'))
        Data.set(self.combine, 'config.process.gid', self.get_host_var(f'auth__getent_group.{group_}.gid'))
    
    def __resolve_meta_paths(self) -> None:
        Data.set(self.combine, '_meta.actions.install_semaphore', False)
        find_bin = dict(self.get_host_var('semaphore__find_bin', {}))
        is_found = Validate.task_cmd_failed(find_bin)

        if is_found:
            Data.set(self.combine, '_meta.paths.bin', str(find_bin.get('stdout')).strip())
        else:
            Data.set(self.combine, '_meta.actions.install_semaphore', True)

        user_ = Data.get(self.ret, 'process.user.name')
        home_ = self.get_host_var(f'auth__getent_user.{user_}.home')
        
    def __resolve_meta_facts(self) -> None:
        arch = self.get_host_var('ansible_facts.architecture', Sentinel.UNSET)
        ver = self.get_host_var('semaphore__.role.version', '')

        Utils.raise_if(
           Validate.blank(arch),
            f'ansible_facts.architecture is blank for {self.host}',
        )
        Utils.raise_if(
           Validate.blank(arch),
            f'semaphore__role.version is blank for {self.host}',
        )

        arch = Utils.architecture(arch)
        filename = f'semaphore_{ver}_linux_{arch['apt']}.deb'
        Data.set(self.combine, '_meta.arch', arch)
        Data.set(
            self.combine, 
            '_meta.url.semaphore_deb', 
            f'https://github.com/semaphoreui/semaphore/releases/download/v{ver}/{filename}'
        )
        Data.set(
            self.combine, 
            '_meta.url.semaphore_deb_checksum', 
            f'https://github.com/semaphoreui/semaphore/releases/download/v{ver}/semaphore_{ver}_checksums.txt'
        )
        