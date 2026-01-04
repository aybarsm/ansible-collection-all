### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, te, dt, abc,
    data_path, 
    App,
)
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.utils.plugins.module_utils.support.model import (
    Model, field
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support._model.misc import (
    CallMixin, PipeMixin, ModeMatch
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support.process import (
    ProcessResult, 
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.support.validator import Validator
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ManagerModules:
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
    
    def get(self) -> t.Optional[t.Union[ActionBase, LookupBase]]:
        if self.action != None:
            return self.action
        elif self.lookup != None:
            return self.lookup
        
        return None

class Manager(abc.ABC, CallMixin, PipeMixin):
    meta: Fluent = Fluent()
    args: Fluent = Fluent()
    vars: Fluent = Fluent()
    ret: Fluent = Fluent()
    modules: ManagerModules = ManagerModules()

    def __init__(
        self, 
        args: t.Mapping[str, t.Any] = {}, 
        vars: t.Mapping[str, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ):        
        self.prepare(args, vars, module)

        if App.Validate.Data.has_method(self, '_calback_post_init'):
            self.call(getattr(self, '_calback_post_init'))

    def prepare(
        self, 
        args: t.Mapping[str, t.Any], 
        vars: t.Mapping[str, t.Any], 
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
    ) -> None:
        if App.Validate.Data.has_method(self, '_calback_pre_prepare'):
            self.call(getattr(self, '_calback_pre_prepare'))
        
        schema = self._get_operation_validation_schema(args, vars, module)
        
        args = App.Convert.To.primitive(args)
        if App.Validate.Data.filled(schema):
            v = Validator(schema, allow_unknown = True)
            if v.validate(args) != True:
                raise ValueError(v.error_message())
            args = v.normalized(args)

        self.args = Fluent(args)
        self.vars = Fluent(vars)
        self.modules = ManagerModules(module)

        self._resolve_role_name()
        self._resolve_role_tags()
        self._resolve_role_cfg()

        if App.Validate.Data.has_method(self, '_calback_post_prepare'):
            self.call(getattr(self, '_calback_post_prepare'))
    
    def _resolve_role_name(self):
        if self.meta.has('role.name'):
            return

        role = App.Utils.Object.primary_child(self, Manager)
        if isinstance(role, bool):
            return
        
        role_name = App.Str.case_snake(role.__name__.strip()).strip().strip('_')
        self.meta.set('role.name', role_name)
    
    def _resolve_role_tags(self):
        for type_ in ['run', 'skip']:
            if not self.meta.has(f'tags.{type_}'):
                continue
            
            tags = list(self.vars.get(f'ansible_{type_}_tags', [])) + list(self.args.get(f'config.tags.{type_}', []))
            self.meta.set(f'tags.{type_}', list(set(tags)))
    
    def _resolve_role_cfg(self)-> None:
        if self.meta.has('role.cfg'):
            return
        
        role_name = self.meta.get('role.name', '')
        if App.Validate.Data.blank(role_name):
            return
        
        host = self.host()
        role_name = str(role_name).strip().strip('_').strip()
        role_var_keys = set(list(self.vars.keys()) + list(self.host_vars(host=host, default={}).keys()))
        role_var_keys = [key_ for key_ in role_var_keys if str(key_).startswith(f'{role_name}__')]
        self.meta.set('role.var.keys', role_var_keys)

        role_cfg = {App.Str.chop_start(key_, f'{role_name}__'): self.host_var_default(host, key_) for key_ in role_var_keys}
        self.meta.set('role.cfg', role_cfg)

    def get_result(self):
        if self.op() != '' and App.Validate.Data.has_method(self, self.op()):
            getattr(self, self.op())()

        return {'result': App.Convert.To.Ansible.storage(self.ret.all())}
    
    def _template(self, data: t.Any, **kwargs)-> t.Any:
        if App.Validate.Data.blank(data):
            return data

        if self.modules.get() == None:
            raise RuntimeError('No module found to access templar')
        
        return App.Convert.From.template(self.modules.get()._templar, data, **kwargs) #type: ignore[assignment]

    def op(self) -> str:
        return str(self.args.get('op', '')).strip()

    def host(self, default: t.Any = None)-> t.Any:
        return self.vars.get('inventory_hostname', default)
    
    def inventory(self, **kwargs) -> list[str]:
        inventory = list(self.vars.get('groups.all', []))
        
        if kwargs.pop('remote', False) == True:
            inventory = App.Data.difference(inventory, ['vars'])

        return inventory

    def host_vars(self, host: str = '', key: str = '', default: t.Any = None) -> t.Any:
        host = self.host() if host.strip() == '' else host
        return self.vars.get(data_path('hostvars', host, key), default)
    
    def host_ansible_facts(self, host: str, key: str, default: t.Any = None) -> t.Any:
        return self.vars.get(data_path('hostvars', host, 'ansible_facts', key), default)

    def domain(self, host: str = '')-> str:
        if host.strip() == '':
            host = self.host()
        
        return self.host_var_default(host, '_domain', 'blrm')
    
    def host_var_default(self, host: str, key: str, default: t.Any = None) -> t.Any:
        key = data_path(key)
        host_var_key = data_path('hostvars', host, key)
        if self.vars.has(host_var_key):
            return self.vars.get(host_var_key)
        else:
            return self.vars.get(key, default)
    
    def tag_eligible(self, match: str | ModeMatch = ModeMatch.ANY, *tags: str):
        run_ = self.meta.get('tags.run', [])
        if 'all' in run_:
            return True
        
        match = ModeMatch.make(match)
        skip_ = self.meta.get('tags.skip', [])

        for tag in tags:
            res = match.is_(tag in run_ and not tag in skip_)
            if res != None:
                return res
        
        return match.final()
    
    def is_op(self, op: str) -> bool:
        return self.op() == op.strip()
    
    def _exec_cmd(self, *args, **kwargs) -> ProcessResult:
        if self.modules.action == None:
            raise RuntimeError('Action module not found to execute low level command')

        res = self.modules.action._low_level_execute_command(*args, **kwargs)
        return ProcessResult(rc=int(res['rc']), out=res['stdout'], err=res['stderr']) #type: ignore[assignment]
    
    def _exec_module(self, **kwargs):
        if self.modules.action == None:
            raise RuntimeError('Action module not found to execute module')
        
        kwargs = dict(kwargs)
        kwargs['task_vars'] = self.vars.all()

        return self.modules.action._execute_module(**kwargs)
    
    def inventory_groups(self) -> list[str]:
        return list(dict(self.vars.get('groups', {})).keys())
    
    @abc.abstractmethod
    def _get_operation_validation_schema(
        self, 
        args: t.Mapping[str, t.Any], 
        vars: t.Mapping[str, t.Any],
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
    ) -> dict:
        pass

    @classmethod
    def make(
        cls, 
        args: t.Mapping[str, t.Any] = {}, 
        vars: t.Mapping[str, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ) -> te.Self:        
        return cls(args, vars, module)