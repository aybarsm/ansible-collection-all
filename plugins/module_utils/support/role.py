### BEGIN: Imports
import typing as t
import dataclasses as dt
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.support.utils import Utils
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

@dt.dataclass(init=True, frozen=True, kw_only=True)
class RoleVarConfig:
    type: t.Literal['list', 'dict', 'list_of_dicts', 'bool'] = dt.field(init=True)
    exclude: t.Sequence[t.Literal['cli', 'host', 'group', 'all', 'data', 'base']] = dt.field(init=True, default_factory=list)
    unique: t.Optional[bool] = dt.field(init=True, default=None)
    unique_by: t.Optional[t.Union[str, t.Sequence[str]]] = dt.field(init=True, default=None)
    combine_by: t.Optional[t.Union[str, t.Sequence[str]]] = dt.field(init=True, default=None)
    filter: t.Optional[bool] = dt.field(init=True, default=None)
    combine_kwargs: t.Mapping[str, t.Any] = dt.field(init=True, default_factory=dict)
    default: t.Any = dt.field(init=True, default=Sentinel.UNSET)
    then: t.Mapping[str, t.Any] = dt.field(init=True, default_factory=dict)

    def thenCombine(self) -> t.Mapping[str, t.Union[str, t.Sequence[str]]]:
        return Data.get(self.then, 'combine', {})
    
    def thenUnset(self) -> t.Union[str, t.Sequence[str]]:
        return Data.uniq(Convert.to_list(Data.get(self.then, 'unset', [])))

    def isType(self, of: t.Literal['list', 'dict', 'list_of_dicts', 'bool']) -> bool:
        return self.type == of
    
    def isExcluded(self, of: str) -> bool:
        return len(self.exclude) > 0 and of in self.exclude
    
    def hasThenCombine(self) -> bool:
        return Validate.filled(self.thenCombine())
    
    def hasThenUnset(self) -> bool:
        return Validate.filled(self.thenUnset())

class Role:
    name: str
    host: t.Optional[str] = None
    args: t.Mapping[str, t.Any] = {}
    vars: t.Mapping[str, t.Any] = {}
    vars_config: dict[str, RoleVarConfig] = {}
    module: t.Optional[t.Union[ActionBase, LookupBase]] = None
    ret: dict[str, t.Any] = {}

    def __init__(
        self,
        *,
        name: str, 
        host: t.Optional[str] = None,
        vars: t.Optional[t.Mapping[str, t.Any]] = None,
        args: t.Optional[t.Mapping[str, t.Any]] = None,
        vars_config: t.Optional[t.Mapping[str, t.Union[t.Mapping[str, t.Any], RoleVarConfig]]] = None,
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
    ):
        self.name = name.strip().strip('_').strip()
        self.vars = vars if vars else {}
        self.args = args if args else {}
        self.module = module
        self.vars_config = self.resolve_role_vars_config(vars_config)
        self.host = self.resolve_host(host)

    def resolve_role_vars(self) -> None:
        if not self.module:
            raise ValueError('Module not found for resolving vars to merge role vars.')

        if Validate.blank(self.vars) or Validate.blank(self.vars_config):
            return
        
        ret: dict[str, t.Any] = {}
        for name, cfg in self.vars_config.items():
            name = name.strip().strip('_').strip()
            results = {}
            for suffix in ['cli', 'host', 'group', 'all', 'data', 'base']:
                if cfg.isExcluded(suffix):
                    continue
                
                var_name = self.resolve_role_var_name(name, suffix)
                val = self.get_host_var(var_name, Sentinel.UNSET)
                
                if Validate.broken_repr(val):
                    raise ValueError(f'The [{var_name}] could not be resolved: {val}')
                
                if Validate.blank(val):
                    continue

                val = self._resolve_role_var_suffix_value(val, suffix, cfg.type)

                if Validate.blank(val):
                    continue
                
                results[suffix] = val
            
            ret[name] = self._resolve_role_var_type_value(cfg, results)
                
        for name, cfg in self.vars_config.items():
            if (cfg.isType('dict') or cfg.isType('list_of_dicts')):
                if cfg.hasThenCombine():
                    combines = []
                    combine_kwargs = dict(cfg.then.get('combine_kwargs', {}))
                    
                    for to_, froms_ in cfg.thenCombine().items():
                        to_ = ('' if Validate.blank(to_) else Convert.to_data_path(to_)).strip()
                        to_ = Str.chop_start(to_, name).strip().strip('.').strip()
                        
                        for from_ in Convert.to_list(froms_):
                            from_ = Convert.to_data_path(str(from_).strip())

                            if from_.startswith('var:'):
                                item_val_ = self.get_host_var(Str.chop_start(from_, 'var:').strip(), {})
                            else:
                                item_val_ = Data.get(ret, from_, {})
                            
                            if not isinstance(item_val_, t.Mapping):
                                item_val_ = Data.set({}, to_, item_val_)
                            
                            combines.append(item_val_)
                    
                    if len(combines) > 0:
                        
                
                if cfg.hasThenUnset():
                    keys_ = [Str.start(Convert.to_data_path(key_), f'{name}.') for key_ in cfg.thenUnset()]
                    Data.unset(ret, *keys_)
        
        self.ret = ret
    
    def resolve_role_vars_config(
        self,
        config: t.Optional[t.Mapping[str, t.Union[t.Mapping[str, t.Any], RoleVarConfig]]] = None,
        /,
    ) -> dict[str, RoleVarConfig]:
        if not config or Validate.blank(config):
            config = dict(self.get_host_var(self.resolve_role_var_name('vars_config', is_private=True), {}))
        
        ret = {}
        for name, cfg in config.items():
            ret[name] = cfg if isinstance(cfg, RoleVarConfig) else RoleVarConfig(**cfg)
        
        return ret

    def resolve_host(
        self,
        host: t.Optional[str] = None,
        /,
    ) -> t.Optional[str]:
        if Validate.filled(host):
            return host
        
        return self.get_arg('config.host', None)
    
    def _templar(self):
        if not self.module:
            raise RuntimeError('No module found to access templar')
        
        return self.module._templar

    def _template(self, data: t.Any, /, **kwargs)-> t.Any:
        if Validate.blank(data):
            return data
        
        return Convert.from_template(self._templar(), data, **kwargs)

    def _resolve_role_var_suffix_value(self, value: t.Any, suffix: str, type_: str) -> t.Any:
        value = self._template(value)

        if suffix == 'cli':
            value = Convert.to_text(value, strip_quotes=True)
            value = Convert.to_primitive_iterable(value) if type_ != 'bool' else value
        
        if type_ == 'bool':
            return True if Validate.truthy(value) else (False if Validate.falsy(value) else None)
        
        if type_ in ['list', 'list_of_dicts']:
            return Convert.to_enumeratable(value)
        
        return value

    def _resolve_role_var_type_value(self, cfg: RoleVarConfig, results: dict[str, t.Any]) -> t.Any:
        if Validate.blank(results):
            if cfg.default != Sentinel.UNSET:
                return cfg.default
            elif cfg.type in ['list', 'list_of_dicts']:
                return []
            elif cfg.type == 'dict':
                return {}
            
            return None

        if cfg.type == 'dict':
            return self._resolve_role_var_dict_type(cfg, results)
        elif cfg.type == 'bool':
            return self._resolve_role_var_bool_type(results)
        elif cfg.type == 'list':
            return self._resolve_role_var_list_type(cfg, results)
        else:
            return self._resolve_role_var_list_of_dicts_type(cfg, results)
        
    def _resolve_role_var_dict_type(
        self, 
        cfg: RoleVarConfig, 
        results: dict[str, t.Any], 
    ) -> dict[t.Any, t.Any]:
        combine_kwargs = dict(cfg.combine_kwargs)
        combine_kwargs['reverse'] = True
        filterable = cfg.filter == True

        ret = Data.pydash().filter_(
            results.values(),
            lambda item: isinstance(item, t.Mapping) and (not filterable or Validate.item_exec(item))
        )

        return  Data.combine(*ret, **combine_kwargs)
    
    def _resolve_role_var_bool_type(
        self, 
        results: dict[str, t.Any], 
    ) -> t.Optional[bool]:
        for result in results.values():
            if result in [True, False]:
                return result
        
        return None
    
    def _resolve_role_var_list_type(
        self, 
        cfg: RoleVarConfig,
        results: dict[str, t.Any], 
    ) -> t.Optional[list[t.Any]]:
        ret = Data.flatten(results.values(), 1)

        if cfg.unique == True:
            ret = Data.pydash().uniq(ret)
        
        return ret
    
    def _resolve_role_var_list_of_dicts_type(
        self, 
        cfg: RoleVarConfig,
        results: dict[str, t.Any], 
    ) -> list[dict[t.Any, t.Any]]:
        ret = Data.flatten(results.values(), 1)
        filterable = cfg.filter == True
        unique_by: list[str] = Convert.to_list(cfg.unique_by) if Validate.filled(cfg.unique_by) else []
        combine_by: list[str] = Convert.to_list(cfg.combine_by) if Validate.filled(cfg.combine_by) else []
        combine_kwargs = dict(cfg.combine_kwargs)
        combine_kwargs['reverse'] = True
        
        ret = Data.pydash().filter_(
            ret,
            lambda item: isinstance(item, t.Mapping) and (not filterable or Validate.item_exec(item))
        )

        if Validate.blank(ret):
            return []

        if len(unique_by) > 0:
            ret = Data.uniq_by(ret, unique_by)

        if len(combine_by) > 0:
            ret = Data.combine_by(ret, combine_by, **combine_kwargs)
        
        return ret #type: ignore[assignment]
    
    def resolve_role_var_name(self, name: str, suffix: t.Optional[str] = None, /, is_private: bool = False) -> str:
        name = Str.chop_start(name.strip().strip('_'), self.name).strip().strip('_')
        suffix = suffix.strip().strip('_') if suffix else ''
        ret = f'{self.name}__{name}'

        if Validate.filled(suffix) and suffix != 'base':
            ret = f'{ret}_{suffix}'
        
        if is_private:
            ret = f'__{ret}'
            
        return ret
    
    def get_op(self) -> str:
        return str(self.get_arg('op', '')).strip()

    def get_result(self) -> dict:
        op = self.get_op()
        if op != '' and hasattr(self, op) and callable(getattr(self, op)):
            getattr(self, op)()

        return {'result': self.ret}
    
    def get_host_var(self, key: str, default: t.Any = None) -> t.Any:
        key = Convert.to_data_path(key)
        host_var_key = Convert.to_data_path('hostvars', self.host, key) if self.has_host() else None #type: ignore[assignment]
        
        if host_var_key and self.has_var(host_var_key):
            return self.get_var(host_var_key, default)
        
        return self.get_var(key, default)
    
    def has_host(self) -> bool:
        return Validate.filled(self.host)
    
    def has_var(self, key: str) -> bool:
        return Data.has(self.vars, Convert.to_data_path(key))
    
    def get_var(self, key: str, default: t.Any = None) -> t.Any:
        return Data.get(self.vars, Convert.to_data_path(key), default)
    
    def get_arg(self, key: str, default: t.Any = None) -> t.Any:
        return Data.get(self.args, Convert.to_data_path(key), default)
    
    def get_play_hosts(self) -> list[str]:
        return self.get_var('ansible_play_hosts_all', [])
    
    def get_play_batch(self) -> list[str]:
        return self.get_var('ansible_play_batch', [])