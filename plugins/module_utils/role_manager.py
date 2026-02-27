### BEGIN: Imports
import typing as t
import typing_extensions as te
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class RoleManagerModules:
    action: t.Optional[ActionBase] = None
    lookup: t.Optional[LookupBase] = None

    def __init__(self, *modules: None | ActionBase | LookupBase):
        for module in modules:
            if isinstance(module, ActionBase):
                self.action = module
            elif isinstance(module, LookupBase):
                self.lookup = module
    
    @property
    def has_module(self) -> bool:
        return self.get() != None
    
    def get(self) -> t.Union[ActionBase, LookupBase]:
        if self.action != None:
            return self.action
        elif self.lookup != None:
            return self.lookup
        
        raise RuntimeError('No eligible module exist.')

class RoleManager:
    args: t.Mapping = {}
    vars: t.Mapping = {}
    ret: dict = {}
    modules: RoleManagerModules

    def __init__(
        self, 
        args: t.Mapping[t.Any, t.Any] = {}, 
        vars: t.Mapping[t.Any, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ):
        self.args = args
        self.vars = vars
        self.modules = RoleManagerModules(module)
    
    @classmethod
    def make(
        cls, 
        args: t.Mapping[t.Any, t.Any] = {}, 
        vars: t.Mapping[t.Any, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ) -> te.Self:
        return cls(args, vars, module)
    
    def get_op(self) -> str:
        return str(self.args.get('op', '')).strip()
    
    def get_inventory(self) -> list[str]:
        return [host for host in list(self.vars.get('groups.all', [])) if host in ['vars']]
    
    def get_host(self) -> t.Optional[str]:
        host = str(self.vars.get('inventory_hostname', '')).strip()
        return host if host != '' else None
    
    def get_play_hosts(self) -> list[str]:
        return list(self.vars.get('ansible_play_hosts_all', []))
    
    def get_play_batch(self) -> list[str]:
        return list(self.vars.get('ansible_play_batch', []))
    
    def get_result(self) -> dict:
        op = self.get_op()
        if op != '' and hasattr(self, op) and callable(getattr(self, op)):
            getattr(self, op)()

        return {'result': self.ret}