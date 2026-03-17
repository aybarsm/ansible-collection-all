### BEGIN: Imports
import typing as t
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible.errors import AnsibleLookupError, AnsibleAction as AnsibleActionError
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    dp, blank, filled, data_get, data_has, from_template, value, sentinel, filled_or,
    to_text, 
)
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
        if filled(host):
            return host
        
        ret = self.get_arg('config.host', sentinel().UNSET)
        if filled(ret):
            return ret

        return self.get_var('inventory_hostname', None)
    
    def _templar(self):
        self._validate_module_existence('No module found to access templar')
        
        return self.module._templar #type: ignore[assignment]

    def _template(self, data: t.Any, /, **kwargs)-> t.Any:
        if blank(data):
            return data
        
        return from_template(self._templar(), data, **kwargs)
    
    def get_op(self) -> str:
        return str(self.get_arg('op', '')).strip()

    def get_result(self) -> dict:
        op = self.get_op()

        if op != '' and hasattr(self, op) and callable(getattr(self, op)):
            getattr(self, op)()
        else:
            raise ValueError(f'Unknown Operation: {op}')

        if self.ret_using:
            return {'result': self.ret_using()}

        return {'result': self.ret}
    
    def get_host_var(
        self, 
        key: str, 
        default: t.Any = None, 
        /, 
        host: t.Optional[str] = None, 
        strict: bool = False,
    ) -> t.Any:
        key = dp(key)
        host_var_key = None
        
        if host:
            host_var_key = dp('hostvars', host, key)
        elif self.has_host():
            host_var_key = dp('hostvars', self.host, key)
        
        if host_var_key:
            if self.has_var(host_var_key):
                return self.get_var(host_var_key, default)
            elif strict:
                return default
        
        return self.get_var(key, default)
    
    def has_host(self) -> bool:
        return filled(self.host)
    
    def has_var(self, key: str) -> bool:
        return data_has(self.vars, key)
    
    def get_var(self, key: str, default: t.Any = None) -> t.Any:
        return data_get(self.vars, key, default)
    
    def get_arg(self, key: str, default: t.Any = None) -> t.Any:
        return data_get(self.args, key, default)
    
    def get_play_hosts(self, *, exclude: t.Sequence[str] = []) -> list[str]:
        return [host for host in self.get_var('ansible_play_hosts_all', []) if not host in exclude]
    
    def get_play_batch(self, *, exclude: t.Sequence[str] = []) -> list[str]:
        return [host for host in self.get_var('ansible_play_batch', []) if not host in exclude]
    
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
        return sentinel().play_vars(
            play_hosts=self.get_play_hosts(),
            play_batch=self.get_play_batch(),
            play_name=self.get_play_name(),
            inventory_file=self.get_inventory_file(),
            config_file=self.get_config_file(),
            playbook_dir=self.get_playbook_dir(),
        )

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