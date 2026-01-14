### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, te, dt, abc,
    ENUMERATABLE, 
    data_path, blank, filled, to_text, truthy, falsy, raise_if, filled_or, 
    to_enumeratable, dump_, 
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
    
    def get(self) -> t.Union[ActionBase, LookupBase]:
        if self.action != None:
            return self.action
        elif self.lookup != None:
            return self.lookup
        
        raise RuntimeError('No eligible module exist.')

class Manager(abc.ABC, CallMixin, PipeMixin):
    meta: Fluent = Fluent()
    args: Fluent = Fluent()
    vars: Fluent = Fluent()
    ret: Fluent = Fluent()
    modules: ManagerModules = ManagerModules()

    def __init__(
        self, 
        args: t.Mapping[t.Any, t.Any] = {}, 
        vars: t.Mapping[t.Any, t.Any] = {},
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

        args = dict(args)
        if not 'config' in args:
            args['config'] = {}

        self.args = Fluent(args)
        self.vars = Fluent(vars)
        self.modules = ManagerModules(module)

        self._resolve_role_name()
        self._resolve_play_tags()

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
    
    def _resolve_play_tags(self):
        for type_ in ['run', 'skip']:
            tags = list(self.host_var_default(self.host(), f'ansible_{type_}_tags', []))
            tags.extend(self.args.get(f'config.tags.{type_}', []))

            self.meta.set(f'tags.{type_}', set(tags))
    
    def _resolve_role_cfg(self, host: str = '') -> dict[str, t.Any]:
        role_name = self.meta.get('role.name', '')
        raise_if(
            blank(role_name),
            'Could not resolve role name for role cfg'
        )
        
        host = self.host() if blank(host) else host
        vars_cfg = self.host_var_default(host, f'__{role_name}__vars_config', App.Sentinel.UNSET)
        
        raise_if(
            blank(vars_cfg),
            f'Variable [__{role_name}__vars_config] is blank for role config'
        )
        
        vars_cfg = App.Data.group_by(vars_cfg, 'type')
        ret = {}
        for type_, vars in vars_cfg.items():
            if type_ not in ['list', 'dict', 'list_of_dicts', 'bool']:
                raise ValueError(f'Invalid var config type [{type_}]')
            
            for name, cfg in vars.items():
                name = App.Str.chop_start(name, role_name).strip('_')
                exclude = set(to_enumeratable(cfg.get('exclude', [])))
                results = {}
                
                for suffix in ['cli', 'host', 'group', 'all', 'data', 'base']:
                    if suffix in exclude:
                        continue
                    
                    var_name = f'{role_name}__{name}' + (f'_{suffix}' if suffix != 'base' else '')
                    
                    val = self.host_var_default(host, var_name, App.Sentinel.UNSET)
                    raise_if(
                        App.Validate.Data.broken_repr(val),
                        f'The [{var_name}] could not be resolved: {val}'
                    )

                    if blank(val):
                        continue

                    val = self._resolve_var_suffix_value(val, suffix, type_)

                    if blank(val):
                        continue

                    results[suffix] = val

                if blank(results):
                    if 'default' in cfg:
                        ret[name] = cfg['default']
                    elif type_ in ['list', 'list_of_dicts']:
                        ret[name] = []
                    elif type_ == 'dict':
                        ret[name] = {}
                    
                    continue
                
                var_value = App.Sentinel.DISCARD

                if type_ == 'dict':
                    var_value = self._resolve_dict_var(cfg, results)
                elif type_ == 'bool':
                    var_value = self._resolve_bool_var(results)
                elif type_ == 'list':
                    var_value = self._resolve_list_var(cfg, results)
                elif type_ == 'list_of_dicts':
                    var_value = self._resolve_list_of_dicts_var(cfg, results)

                if var_value != App.Sentinel.DISCARD:
                    ret[name] = var_value
        
        return ret
    
    def _resolve_var_suffix_value(self, value: t.Any, suffix: str, type_: str) -> t.Any:
        value = self._template(value)

        if suffix == 'cli':
            value = to_text(value, strip_quotes=True)
            value = App.Convert.To.json_safe(value) if type_ != 'bool' else value
        
        if type_ == 'bool':
            return True if truthy(value) else (False if falsy(value) else None)
        
        if type_ in ['list', 'list_of_dicts']:
            return App.Convert.To.enumeratable(value)
        
        return value
    
    def _resolve_dict_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> dict[t.Any, t.Any]:
        combine_kwargs = cfg.get('combine', {})
        combine_kwargs['reverse'] = True

        return  App.Data.combine(*results.values(), **combine_kwargs)
    
    def _resolve_bool_var(
        self, 
        results: dict[str, t.Any], 
    ) -> t.Optional[bool]:
        return App.Data.find(results.values(), lambda item: item in [True, False])
    
    def _resolve_list_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> t.Optional[list[t.Any]]:
        ret = App.Data.flatten(results.values(), 1)

        if truthy(cfg.get('unique', None)):
            ret = App.Data.uniq(ret)
        
        return ret
    
    def _resolve_list_of_dicts_var(
        self, 
        cfg: dict[str, t.Any], 
        results: dict[str, t.Any], 
    ) -> t.Optional[list[t.Mapping[t.Any, t.Any]]]:
        ret = App.Data.flatten(results.values(), 1)
        filterable = truthy(cfg.get('filter', None))
        unique_by: list[str] = App.Convert.To.enumeratable(cfg.get('unique_by', []))
        combine_by: list[str] = App.Convert.To.enumeratable(cfg.get('combine_by', []))
        combine_kwargs = dict(cfg.get('combine', {}))
        combine_kwargs['reverse'] = True
        no_dot = cfg.pop('no_dot', None) == True

        ret = App.Data.reject(
            ret, 
            lambda item: not isinstance(item, t.Mapping) or (filterable and (truthy(item.get('_skip', None)) or falsy(item.get('_keep', None))))
        )

        if App.Validate.Data.blank(ret):
            return None

        if len(unique_by) > 0:
            ret = App.Data.uniq_by(ret, unique_by)

        if len(combine_by) > 0:
            ret = App.Data.combine_by(ret, combine_by, no_dot, **combine_kwargs)
        
        return ret

    def get_result(self):
        if self.op() != '' and App.Validate.Data.has_method(self, self.op()):
            getattr(self, self.op())()

        return {'result': App.Convert.To.Ansible.storage(self.ret.all())}
    
    def _templar(self):
        if not self.modules.has_module:
            raise RuntimeError('No module found to access templar')
        
        return self.modules.get()._templar
    
    def _template(self, data: t.Any, /, **kwargs)-> t.Any:
        if App.Validate.Data.blank(data):
            return data
        
        # templar = self.modules.get()._templar
        # templar.available_variables = self.vars.all()
        
        return App.Convert.From.template(self._templar(), data, **kwargs)
    
    def _evaluate_expression(self, expression: str, /, **kwargs) -> t.Any:
        if not self.modules.has_module:
            raise RuntimeError('No module found to access templar')
        
        expression = expression.strip().strip('{').strip('}').strip()
        
        if not App.Validate.Ansible.trusted_template(expression):
                expression = App.Convert.To.Ansible.trusted_template(expression)
            
        return App.Caller.call(self._templar().evaluate_expression, {'args': [expression], 'kwargs': kwargs}) #type: ignore[assignment]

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
    
    def _resolve_role_tags(self, tags: str | t.Sequence[str], ensure: bool = True) -> set[str]:
        ret = []

        if ensure:
            role_name = self.meta.get('role.name', '')
            raise_if(
                blank(role_name),
                'Could not resolve role name for ensured tags'
            )
        
        for tag in App.Convert.To.enumeratable(tags):
            tag = str(tag).strip().strip(':').strip()
            full = App.Str.start(tag, f'{role_name}::')
            short = App.Str.chop_start(full, f'{role_name}::')
            ret.extend([full, short])
        
        return set(ret)
    
    def tag_eligible(
        self,
        *tags: str, 
        match: str | ModeMatch = ModeMatch.ANY, 
        ensure: bool = True,
    ):
        if len(tags) == 0:
            raise ValueError('No tags provided to check eligibility')
        
        run_ = self.meta.get('tags.run', [])
        if 'all' in run_:
            return True
        
        match = ModeMatch.make(match)
        skip_ = self.meta.get('tags.skip', [])

        for tag in self._resolve_role_tags(tags, ensure):
            res = match.early(tag in run_ and not tag in skip_)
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

    @classmethod
    def make(
        cls, 
        args: t.Mapping[str, t.Any] = {}, 
        vars: t.Mapping[str, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ) -> te.Self:        
        return cls(args, vars, module)

    @abc.abstractmethod
    def _get_operation_validation_schema(
        self, 
        args: t.Mapping[str, t.Any], 
        vars: t.Mapping[str, t.Any],
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
    ) -> dict:
        pass