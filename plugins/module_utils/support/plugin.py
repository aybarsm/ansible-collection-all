### BEGIN: Imports
import typing as t
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible.errors import AnsibleLookupError, AnsibleAction as AnsibleActionError
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    data_combine, dp, blank, filled, data_get, data_has, from_template, value, sentinel, filled_or,
    to_text, from_cli, data_set, data_uniq, dump, 
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Plugin:
    host: t.Optional[str] = None
    args: t.Mapping[str, t.Any] = {}
    vars: t.Mapping[str, t.Any] = {}
    module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ret: dict[str, t.Any] = {}
    ret_using: t.Optional[t.Callable] = None

    def __init__(
        self,
        *,
        host: t.Optional[str] = None,
        vars: t.Optional[t.Mapping[str, t.Any]] = None,
        args: t.Optional[t.Mapping[str, t.Any]] = None,
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
    ):
        self.vars = vars if vars else {}
        self.args = args if args else {}
        self.module = module
        self.host = self.resolve_host(host)

    def resolve_host(
        self,
        host: t.Optional[str] = None,
        /,
    ) -> t.Optional[str]:
        if host and host.strip() != '':
            return host.strip()
        
        host = self.get_arg('config.host', self.get_arg('host'))
        if host and host.strip() != '':
            return host.strip()

        return self.get_var('inventory_hostname', None)
    
    def _templar(self):
        self._validate_module_existence('No module found to access templar')
        
        return self.module._templar #type: ignore[assignment]

    def _template(self, data: t.Any, /, **kwargs)-> t.Any:
        if blank(data):
            return data
        
        return from_template(self._templar(), data, **kwargs)

    def _template_raw(self, data: str, /, **kwargs)-> t.Any:
        data = Str.wrap(data, '{{ ', ' }}')
        
        if not Validate.ansible_trusted_template(data):
            data = Convert.to_ansible_trusted_template(data)
        
        return self._templar().template(data, **kwargs) #type: ignore[assignment]
    
    def get_op(self) -> str:
        return str(self.get_arg('op', '')).strip()
    
    def get_ret(self) -> dict:
        op = self.get_op()

        if op != '' and hasattr(self, op) and callable(getattr(self, op)):
            getattr(self, op)()
        else:
            raise ValueError(f'Unknown Operation: {op}')
        
        return self.ret

    def get_result(self) -> dict:
        return {'result': self.get_ret()}
    
    def get_host_var(
        self, 
        key: str, 
        default: t.Any = None, 
        /, 
        host: t.Optional[str] = None, 
        strict: bool = False,
    ) -> t.Any:
        key = dp(key)
        host = host if host else (self.host if self.has_host() else None)
        host_key = dp('hostvars', host, key) if host else None
        
        if host_key and strict and not self.has_var(host_key):
            return default
        
        return self.get_var(host_key, self.get_var(key, default)) if host_key else self.get_var(key, default)
    
    def has_host(self) -> bool:
        return filled(self.host)
    
    def has_var(self, key: str) -> bool:
        return data_has(self.vars, key)
    
    def get_var(self, key: str, default: t.Any = None) -> t.Any:
        return data_get(self.vars, key, default)
    
    def get_arg(self, key: str, default: t.Any = None) -> t.Any:
        return data_get(self.args, key, default)
    
    def _get_ansible_list(self, key: str, *, exclude: t.Sequence[str] = []) -> list:
        key = Str.start(Str.case_snake(key), 'ansible_')
        ret = Plugin.to_ansible_list(self.get_var(key, []))
        return [item for item in ret if not item in exclude]

    def get_play_hosts_all(self, *, exclude: t.Sequence[str] = []) -> list[str]:
        return self._get_ansible_list('play_hosts_all', exclude=exclude)
    
    def get_play_hosts(self, *, exclude: t.Sequence[str] = []) -> list[str]:
        return self._get_ansible_list('play_hosts', exclude=exclude)
    
    def get_play_batch(self, *, exclude: t.Sequence[str] = []) -> list[str]:
        return self._get_ansible_list('play_batch', exclude=exclude)
    
    def get_play_name(self) -> str:
        return self.get_var('ansible_play_name', '')
    
    def get_inventory_file(self) -> str:
        return self.get_var('inventory_file', '')
    
    def get_config_file(self) -> str:
        return self.get_var('ansible_config_file', '')
    
    def get_playbook_dir(self) -> str:
        return self.get_var('playbook_dir', '')
    
    def _validate_module_existence(self, message = 'str') -> None:
        if not self.module:
            raise RuntimeError(message)
    
    def err(self, *args, **kwargs) -> None:
        self.err_if(True, *args, **kwargs)

    def err_if(self, cond, *args, **kwargs) -> None:
        if not value(cond):
            return
        
        if self.module:
            if isinstance(self.module, ActionBase):
                raise AnsibleActionError(*args, **kwargs)
            elif isinstance(self.module, LookupBase):
                raise AnsibleLookupError(*args, **kwargs)
        
        raise RuntimeError(*args, **kwargs)

    def get_play_vars(self) -> dict[str, str]:
        ret = dict(self.get_host_var('blrm__.play', {}))
        
        if filled(ret):
            return ret

        play_hosts = self.get_play_hosts()
        play_batch = self.get_play_batch()
        ret = sentinel().play_vars(
            play_hosts=play_hosts,
            play_batch=play_batch,
            play_name=self.get_play_name(),
            inventory_file=self.get_inventory_file(),
            config_file=self.get_config_file(),
            playbook_dir=self.get_playbook_dir(),
        )

        combine_ = {
            'raw': {
                'hosts': play_hosts,
                'batch': play_batch,
            },
            'tags': {
                'run': data_uniq(self.get_var('ansible_run_tags', [])),
                'skip': data_uniq(self.get_var('ansible_skip_tags', [])),
            },
        }

        return data_combine(ret, combine_, recursive=True)

    def open_url(self, url, **kwargs):
        from urllib.error import HTTPError, URLError
        from ansible.module_utils.urls import open_url, ConnectionError, SSLValidationError
        
        split_lines = kwargs.pop('split_lines', False) == True

        try:
            response = open_url(url, **kwargs)
        except HTTPError as e:
            self.err("Received HTTP error for %s : %s" % (url, to_text(e)))
        except URLError as e:
            self.err("Failed lookup url for %s : %s" % (url, to_text(e)))
        except SSLValidationError as e:
            self.err("Error validating the server's certificate for %s: %s" % (url, to_text(e)))
        except ConnectionError as e:
            self.err("Error connecting to %s: %s" % (url, to_text(e)))

        if split_lines:
            ret = []
            
            for line in response.read().splitlines():
                ret.append(to_text(line))
            return ret
        
        return to_text(response.read())
    
    def tag_eligible(self, *of: str, match: t.Union[str, ModeMatch] = ModeMatch.ANY) -> bool:
        tags = dict(data_get(self.get_play_vars(), 'tags', {}))
        tags_run = list(data_get(tags, 'run', []))
        
        if 'all' in tags_run:
            return True
        
        tags_skip = list(data_get(tags, 'skip', []))
        match = ModeMatch.make(match)
        
        for check in data_uniq(of):
            check = str(check)
            res = match.early(check in tags_run and not check in tags_skip)

            if res != None:
                return res
        
        return match.final()
    
    @staticmethod
    def to_ansible_list(data: t.Any, /, **kwargs) -> list:
        kwargs = data_combine({
            'split': True,
            'separator': ',',
            'split_filled': True,
            'maxsplit': None,
            'strip': True,
            'strip_quotes': True,
        }, kwargs, recursive=True)

        kwargs['as_list'] = True
        return from_cli(data, **kwargs)
    
    def get_ansible_cache(self):
        cache_name = str(self._template_raw("lookup('ansible.builtin.config', 'CACHE_PLUGIN', on_missing='skip')")).strip()
        
        if blank(cache_name):
            return None
        
        from ansible.plugins.loader import cache_loader
        return cache_loader.get(cache_name)