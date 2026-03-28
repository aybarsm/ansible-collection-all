### BEGIN: Imports
import typing as t
import os, re
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.utils import Utils
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, data_combine, sentinel, blank, data_get, data_set, is_enumeratable, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Sdns(Role):
    def _resolve_conf_value(self, val: t.Any) -> str:
        if isinstance(val, int):
            return str(val)
        elif val == True:
            return 'true'
        elif val == False:
            return 'false'
        else:
            return Str.wrap(str(val), '"', '"')

    def _resolve_conf_entry(self, key: str, val: t.Any) -> str:
        key = str(key).strip()
        
        if is_enumeratable(val):
            val = [self._resolve_conf_value(_) for _ in val]
            val = Str.wrap(str(val), '[ ', ' ]')
        else:
            val = self._resolve_conf_value(val)
        
        return f'{key} = {val}'

    def resolve_deploy_vars(self) -> None:
        self.combine = {}
        self.ret = dict(self.get_host_var('sdns__', {}, strict=True))
        
        self.__resolve_deploy_meta_facts()
    
    def __resolve_deploy_meta_facts(self) -> None:
        ver = data_get(self.ret, 'role.version', sentinel().UNSET)
    
        self.__resolve_deploy_fs_actions()

    def __resolve_deploy_fs_actions(self) -> None:
        actions_fs_file = []
        actions_fs_template = []

        template = {
            'override': data_get(self.ret, 'role.template.systemd.override', {}),
            'config': data_get(self.ret, 'role.template.config', {}),
            'hosts': data_get(self.ret, 'role.template.hosts', {}),
        }

        for name_, item in template.items():
            if blank(item):
                continue
            
            item = dict(item)
            fs_file = item.copy()
            file_dir = os.path.dirname(fs_file['dest'])
            file_dir_segments = Str.split(file_dir, '/', no_empty=True)
            if name_ == 'override' or len(file_dir_segments) > 1:
                del fs_file['dest']
                del fs_file['src']
                fs_file['path'] = file_dir
                fs_file['state'] = 'directory'
                fs_file['recurse'] = True
                actions_fs_file.append(fs_file)

        data_set(self.ret, '_meta.actions.fs.file', actions_fs_file)
        data_set(self.ret, '_meta.actions.fs.template', actions_fs_template)


        # path_override = self.__get_path('override')
        # path_config = self.__get_path('config')
        # path_hosts = self.__get_path('hosts')

        # data_set(self.ret, 'role.version', ver)
        # data_set(self.ret, '_meta.is_.testable', is_testable)
        # data_set(self.ret, '_meta.is_.installed', is_installed)
        # data_set(self.ret, '_meta.actions.install', is_install)

        # arch = Utils.architecture(architecture)
        # filename = f'sdns_{ver}_{arch['base']}.deb'
        # url = f'https://github.com/semihalev/sdns/releases/download/v{ver}/{filename}'

        # data_set(self.ret, '_meta.arch', arch)
        # data_set(self.ret, '_meta.deb.name', filename)
        # data_set(self.ret, '_meta.deb.url', url)

        # actions_fs_file: list[dict[str, t.Any]] = [
        #     # {
        #     #     'path': os.path.dirname(path_override),
        #     #     'state': 'directory',
        #     #     'recurse': True,
        #     #     '_module': {
        #     #         'become': True,
        #     #     }
        #     # }
        # ]

        # path_config_dir = os.path.dirname(path_config)
        # path_config_dir_segments = Str.split(path_config_dir, '/', no_empty=True)
        # if len(path_config_dir_segments) > 1:
        #     actions_fs_file.append({
        #         'path': path_config_dir,
        #         'state': 'directory',
        #         'recurse': True,
        #         # 'owner': 'sdns',
        #         # 'group': 'sdns',
        #         # 'mode': '0644',
        #         '_module': {
        #             'become': False,
        #             # 'become': True,
        #         }
        #     })
        
        # path_hosts_dir = os.path.dirname(path_hosts)
        # path_hosts_dir_segments = Str.split(path_hosts_dir, '/', no_empty=True)
        # if len(path_hosts_dir_segments) > 1:
        #     actions_fs_file.append({
        #         'path': path_hosts_dir,
        #         'state': 'directory',
        #         'recurse': True,
        #         # 'owner': 'sdns',
        #         # 'group': 'sdns',
        #         # 'mode': '0644',
        #         '_module': {
        #             'become': False,
        #             # 'become': True,
        #         }
        #     })

        # actions_fs_template = [
        #     # {
        #     #     'src': str(data_get(self.ret, 'role.template.systemd.override', 'templates/service.override.conf.j2')),
        #     #     'dest': path_override,
        #     #     '_module': {
        #     #         'become': True,
        #     #     }
        #     # },
        #     {
        #         'src': str(data_get(self.ret, 'role.template.config', 'templates/sdns.toml.j2')),
        #         'dest': path_config,
        #         'backup': True,
        #         # 'owner': 'sdns',
        #         # 'group': 'sdns',
        #         'mode': '0644',
        #         '_module': {
        #             'become': False,
        #             # 'become': True,
        #         }
        #     },
        #     {
        #         'src': str(data_get(self.ret, 'role.template.hosts', 'templates/hosts.j2')),
        #         'dest': path_hosts,
        #         # 'owner': 'sdns',
        #         # 'group': 'sdns',
        #         'mode': '0644',
        #         '_module': {
        #             'become': False,
        #             # 'become': True,
        #         }
        #     },
        # ]

        # if is_testable:
        #     actions_fs_template[1]['validate'] = 'sdns --config=%s --test'
        
        # data_set(self.ret, '_meta.actions.fs.file', actions_fs_file)
        # data_set(self.ret, '_meta.actions.fs.template', actions_fs_template)

    def resolve_file_retrieve(self) -> None:        
        for host in self.get_play_batch():
            ver = self.get_host_var('sdns__.role.version', sentinel().UNSET, host=host, strict=True)
            self.err_if(
                blank(ver),
                f'sdns__role.version is blank for {self.host}',
            )
            ver = str(ver)

            if ver in self.ret:
                continue
            
            self.ret[ver] = {
                'checksum': {},
            }

            url_checksum = f'https://github.com/semihalev/sdns/releases/download/v{ver}/sdns-{ver}_sha256sums.txt'
            content_checksum = str(self.open_url(url_checksum, method='GET')).strip()
            for line_ in Str.lines(content_checksum, no_empty=True):
                line_ = Str.whitespaces(line_, no_empty=True, maximum=2)
                self.ret[ver]['checksum'][line_[1]] = line_[0]

            url_conf = f'https://raw.githubusercontent.com/semihalev/sdns/refs/tags/v{ver}/contrib/linux/sdns.conf'
            content_conf = str(self.open_url(url_conf, method='GET')).strip()
            self.ret[ver]['config'] = Convert.from_toml(content_conf).unwrap()
    
    def resolve_post_deploy_vars(self) -> None:
        self.ret = dict(self.get_host_var('sdns__', {}, strict=True))
        config = pydash.find(
            list(self.get_host_var('fs__exec_template.results', [], strict=True)),
            lambda result: data_get(result, 'invocation.dest', sentinel().UNSET) == self.__get_path('config')
        )
        config = config if config else {}
        
        systemd_ = {
            'name': 'sdns.service',
            'enabled': True,
            'state': 'started',
            'daemon_reexec': True,
            'daemon_reload': True,
            '_module': {
                'become': True
            },
        }
        
        is_install = data_get(self.ret, '_meta.actions.install', False) == True
        is_config_changed = data_get(config, 'changed', False) == True

        if not is_install and is_config_changed:
            systemd_['state'] = 'restarted'
        
        data_set(self.ret, '_meta.actions.systemd', systemd_)

        # is_install = data_get(self.ret, '_meta.actions.install')
        # if data_get(self.ret, '_meta.actions.install'):
    
    def __get_path(self, of: t.Literal['override', 'config', 'hosts'], dirname: bool = False, /,) -> str:
        if of == 'override':
            key_, default_ = ['systemd.override', '/usr/local/lib/systemd/system/sdns.service.d/override.conf']
        elif of == 'config':
            key_, default_ = ['config', '/etc/sdns/sdns.toml']
        elif of == 'hosts':
            key_, default_ = ['hosts', '/etc/sdns/watch/hosts']
        
        ret = str(data_get(self.ret, f'role.path.{key_}', default_))

        return os.path.dirname(ret) if dirname else ret
    
    