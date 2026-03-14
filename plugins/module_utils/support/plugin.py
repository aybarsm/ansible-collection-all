### BEGIN: Imports
import typing as t
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    dp, blank, filled, data_get, data_has, from_template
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
        
        return self.get_arg('config.host', None)
    
    def _templar(self):
        if not self.module:
            raise RuntimeError('No module found to access templar')
        
        return self.module._templar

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