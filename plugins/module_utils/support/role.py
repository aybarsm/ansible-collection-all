### BEGIN: Imports
import typing as t
import typing_extensions as te
import dataclasses as dt
import importlib
from ansible.plugins.action import ActionBase
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.all.plugins.module_utils.support.plugin import Plugin
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, blank, filled, sentinel, data_set, data_unset, tap_, data_uniq, dump, truthy, falsy, to_text, 
    to_list, data_has, data_get, filled_or, 
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

@dt.dataclass(init=True, frozen=True, kw_only=True)
class RoleConfig:
    name: str = dt.field(init=True)
    main_var: str = dt.field(init=False)
    tag_prefix: str = dt.field(init=False)
    conf: t.Mapping[str, t.Any] = dt.field(init=True, default_factory=dict)

    def __post_init__(self):
        name = RoleConfig.resolve_name(self.name)

        if name.strip() == '':
            raise RuntimeError('RoleConfig, role name is blank.')
        
        object.__setattr__(self, 'name', name)
        object.__setattr__(self, 'main_var', RoleConfig.resolve_main_var(name))
        object.__setattr__(self, 'tag_prefix', RoleConfig.resolve_tag_prefix(name))
    
    @classmethod
    def make(
        cls, 
        *,
        name: str = '', 
        args: t.Mapping[str, t.Any] = {},
        conf: t.Mapping[str, t.Any] = {},
    ) -> te.Self:
        name = RoleConfig.resolve_name(name, args)

        return cls(**{'name': name, 'conf': conf})
    
    @staticmethod
    def resolve_name(name: str, args: t.Mapping[str, t.Any] = {}, /,) -> str:
        name = filled_or(
            name,
            lambda: data_get(args, 'config.role', ''),
            lambda: data_get(args, 'role', ''),
            None
        )

        if name == None or name.strip() == '':
            return ''
        
        return Str.case_snake(Str.select(name.lower(), '_', alpha=True))
    
    @staticmethod
    def resolve_main_var(role: str = '', args: t.Mapping[str, t.Any] = {}, /,) -> t.Optional[str]:
        role = RoleConfig.resolve_name(role, args)
        
        return Str.finish(role, '__') if role else None

    @staticmethod
    def resolve_tag_prefix(role: str = '', args: t.Mapping[str, t.Any] = {}, /, ) -> t.Optional[str]:
        role = RoleConfig.resolve_name(role, args)
        
        return Str.finish(role, '::') if role else None
    
    def var_name(
        self,
        *parts: str, 
        private: bool = False,
        role: str = '',
    ) -> str:
        if len(parts) == 0:
            return self.main_var
        
        parts_ = [Str.strip(part, None, '_') for part in parts]
        role = RoleConfig.resolve_name(role) if role.strip() != '' else self.name
        parts_.insert(0, Str.finish(role, '_')) #type: ignore[assignment]
        
        if private:
            parts_.insert(0, '_')
        
        return '_'.join(parts_)
    
    def tag(
        self,
        tag: str, 
        /,
        role: str = '',
    ) -> str:
        role = RoleConfig.resolve_name(role) if role.strip() != '' else self.name
        tag = Str.strip(tag, None, ':', role, ':')
        return f'{role}::{tag}'
    
    @staticmethod
    def spec_base() -> str:
        return 'ansible_collections.aybarsm.all.plugins.module_utils.roles'

    @property
    def spec_path(self) -> str:
        return dp(f'{self.spec_base()}.{self.name}')
    
    @property
    def spec_conf_path(self) -> str:
        return dp(f'{self.spec_base()}.constants.{self.name}')

    def to_dict(self):
        return dt.asdict(self)
    
    def to_ansible(self):
        return Data.pydash().map_values_deep(
            self.to_dict(),
            lambda val: Convert.to_ansible_storage(val)
        )

@dt.dataclass(init=True, frozen=True, kw_only=True)
class RoleVarConfig:
    type: t.Literal['list', 'dict', 'list_of_dicts', 'bool'] = dt.field(init=True)
    exclude: t.Sequence[t.Literal['cli', 'host', 'group', 'all', 'data', 'base', 'default']] = dt.field(init=True, default_factory=list)
    unique: t.Optional[bool] = dt.field(init=True, default=None)
    unique_by: t.Optional[t.Union[str, t.Sequence[str]]] = dt.field(init=True, default=None)
    combine_by: t.Optional[t.Union[str, t.Sequence[str]]] = dt.field(init=True, default=None)
    filter: t.Optional[bool] = dt.field(init=True, default=None)
    combine_kwargs: t.Mapping[str, t.Any] = dt.field(init=True, default_factory=dict)
    default: t.Any = dt.field(init=True, default=sentinel().UNSET)
    then: t.Mapping[str, t.Any] = dt.field(init=True, default_factory=dict)
    omitted: list[str] = dt.field(init=False, default_factory=list)

    def thenCombine(self) -> t.Mapping[str, t.Union[str, t.Sequence[str]]]:
        return Data.get(self.then, 'combine', {})
    
    def thenUnset(self) -> t.Union[str, t.Sequence[str]]:
        return Data.uniq(to_list(Data.get(self.then, 'unset', [])))

    def isType(self, of: t.Literal['list', 'dict', 'list_of_dicts', 'bool']) -> bool:
        return self.type == of
    
    def isExcluded(self, of: str) -> bool:
        return len(self.exclude) > 0 and of in self.exclude
    
    def hasThenCombine(self) -> bool:
        return filled(self.thenCombine())
    
    def hasThenUnset(self) -> bool:
        return filled(self.thenUnset())
    
    def to_dict(self):
        return dt.asdict(self)
    
    def to_ansible(self):
        return Data.pydash().map_values_deep(
            self.to_dict(),
            lambda val: Convert.to_ansible_storage(val)
        )

class Role(Plugin):
    role: RoleConfig
    combine: dict[str, t.Any] = {}

    def __init__(
        self,
        *,
        host: t.Optional[str] = None,
        args: t.Optional[t.Mapping[str, t.Any]] = None,
        vars: t.Optional[t.Mapping[str, t.Any]] = None,
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
        role: t.Union[str, RoleConfig] = '', 
        conf: t.Mapping[str, t.Any] = {},
    ):
        super().__init__(host=host, vars=vars, args=args, module=module)
        
        if isinstance(role, RoleConfig):
            self.role = role
        else:
            self.role = RoleConfig.make(name=role, args=self.args, conf=conf)
        
        # if blank(self.ret):
        #     self.ret = dict(self.get_host_var(Role.resolve_role_main_var_name(self.role), {}))
    
    def init(self) -> None:
        self.ret = self.build_role_vars()

    def build_role_vars(
        self, 
        config: t.Mapping[str, t.Union[t.Mapping[str, t.Any], RoleVarConfig]] = {},
        /,
        role: str = '',
    ) -> dict[str, t.Any]:
        self._validate_module_existence('Module not found for resolving vars to merge role vars.')

        if blank(config):
            config = data_get(self.conf, 'vars', {})

        if blank(self.vars) or blank(config):
            return {}

        vars_config: dict[str, RoleVarConfig] = self.build_role_vars_config(config)
        ret: dict[str, t.Any] = {}

        for name, cfg in vars_config.items():
            name = Str.strip(name, None, '_')
            results = {}
            for suffix in ['cli', 'host', 'group', 'all', 'data', 'base', 'default']:
                if cfg.isExcluded(suffix):
                    continue
                
                var_name = self.role.var_name(name, suffix, role=role)
                val = self.get_host_var(var_name, sentinel().UNSET)
                
                if Validate.broken_repr(val):
                    self.err(f'The [{var_name}] could not be resolved: {val}')

                val = self._resolve_role_var_suffix_value(val, suffix, cfg)

                if blank(val):
                    continue

                if isinstance(val, t.Iterable):
                    Data.each_values_deep(
                        val, 
                        lambda val_, segments_: tap_(segments_, lambda _: cfg.omitted.append(dp(*_))) if Validate.ansible_omitted(val_) else val_
                    )
                
                results[suffix] = val
            
            result = self._resolve_role_var_type_value(cfg, results)
            if len(cfg.omitted) > 0 and isinstance(result, t.Iterable):
                result = data_unset(result, *cfg.omitted)

            ret[name] = result
        
        return ret
    
    def build_role_vars_config(
        self,
        config: t.Mapping[str, t.Union[t.Mapping[str, t.Any], RoleVarConfig]],
        /,
    ) -> dict[str, RoleVarConfig]:
        ret = {}
        for name, cfg in config.items():
            ret[name] = cfg if isinstance(cfg, RoleVarConfig) else RoleVarConfig(**cfg)
        
        return ret

    def _resolve_role_var_suffix_value(self, value: t.Any, suffix: str, cfg: RoleVarConfig) -> t.Any:
        if suffix == 'cli':
            if cfg.type == 'bool':
                if truthy(value):
                    return True
                elif falsy(value):
                    return False
                else:
                    return None
            else:
                value = Convert.to_primitive_iterable(to_text(value, strip_quotes=True))
        elif value == sentinel().UNSET and suffix == 'default' and cfg.default != sentinel().UNSET:
            return cfg.default
        else:
            value = self._template(value)

        if Validate.ansible_omitted(value):
            return value
        
        if cfg.type in ['list', 'list_of_dicts']:
            return to_list(value)
        
        return value

    def _resolve_role_var_type_value(
        self,
        cfg: RoleVarConfig,
        results: dict[str, t.Any],
    ) -> t.Any:
        if blank(results):
            if cfg.default != sentinel().UNSET:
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
        unique_by: list[str] = to_list(cfg.unique_by) if filled(cfg.unique_by) else []
        combine_by: list[str] = to_list(cfg.combine_by) if filled(cfg.combine_by) else []
        combine_kwargs = dict(cfg.combine_kwargs)
        combine_kwargs['reverse'] = True
        
        ret = Data.pydash().filter_(
            ret,
            lambda item: isinstance(item, t.Mapping) and (not filterable or Validate.item_exec(item))
        )

        if blank(ret):
            return []

        if len(unique_by) > 0:
            ret = Data.uniq_by(ret, unique_by)

        if len(combine_by) > 0:
            ret = Data.combine_by(ret, combine_by, **combine_kwargs)
        
        return ret #type: ignore[assignment]
    
    @classmethod
    def make(
        cls, 
        *,
        name: str = '', 
        args: t.Mapping[str, t.Any] = {},
        vars: t.Mapping[str, t.Any] = {},
        conf: t.Mapping[str, t.Any] = {},
        module: t.Optional[t.Union[ActionBase, LookupBase]] = None,
        host: t.Optional[str] = None,
    ) -> t.Optional[te.Self]:
        role = RoleConfig.make(name=name, args=args, conf=conf)
        dump(role)
        return None

        # kwargs = {
        #     'name': name,
        #     'host': host,
        #     'vars': vars,
        #     'args': args,
        #     'module': module,
        #     'conf': conf,
        # }

        # role_name = Role.resolve_role_name(name)
        # role_class_name = Str.case_studly(role_name)
        # role_spec_path = f"ansible_collections.aybarsm.all.plugins.module_utils.roles.{role_name}"
        # role_conf_spec_path = f"ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.{role_name}"
        
        # try:
        #     module = importlib.import_module(role_spec_path) #type: ignore[assignment]
        # except Exception as e:
        #     e.add_note(f'Role [{role_name}]: Spec could not find at [{role_spec_path}]')
        #     raise e
        
        # role_class = getattr(module, role_class_name)

        # if not role_class:
        #     raise RuntimeError(f'Role [{role_name}]: Class [{role_class_name}] not found at [{role_spec_path}]')
        
        # if not issubclass(role_class, cls):
        #     raise RuntimeError(f'Role [{role_name}]: Class [{role_class_name}] is not subclass of Role class.')
        
        # if blank(kwargs['conf']):
        #     try:
        #         conf_module = importlib.import_module(role_conf_spec_path) #type: ignore[assignment]
        #         if hasattr(conf_module, 'CONF'):
        #             kwargs['conf'] = getattr(conf_module, 'CONF', {})
        #     except Exception as e:
        #         pass

        # return role_class(**kwargs)
    
    def tag_eligible(self, *of: str, match: t.Union[str, ModeMatch] = ModeMatch.ANY) -> bool:
        of_ = pydash.map_(
            data_uniq(of), 
            lambda tag: Role.resolve_role_tag(self.name, tag),
        )

        return super().tag_eligible(*of_, match=match)
    
    @staticmethod
    def resolve_role_name(role: t.Optional[str] = None, args: t.Mapping[str, t.Any] = {}) -> str:
        role = filled_or(
            role,
            lambda: data_get(args, 'config.role', ''),
            lambda: data_get(args, 'role', ''),
            None
        )

        if role == None or role.strip() == '':
            return ''

        return Str.case_snake(Str.select(role.lower(), '_', alpha=True))
    
    def resolve_role_main_var_name(role_name: str) -> str:
        return Str.finish(Role.resolve_role_name(role_name), '__')
    
    @staticmethod
    def resolve_role_tag(role_name: str, tag: str) -> str:
        return Str.finish(Role.resolve_role_name(role_name), f'::{Role.resolve_role_name(tag)}')
    
    def build_getents(self) -> dict[str, dict[str, dict]]:
        ret = {
            'user': {},
            'group': {},
        }
        auth_conf = {}

        for section in ['user', 'group']:
            ret[section] = dict(self.get_host_var(f'auth__.getent.{section}', {}))
            if filled(ret[section]):
                continue

            fact_name = str(self.get_host_var(f'auth__.config.getent.{section}.fact', ''))
            if filled(fact_name):
                ret[section] = Convert.from_getent(dict(self.get_host_var(f'ansible_facts.{fact_name}', {})), src=section) #type: ignore[assignment]
                continue
            
            db_name = str(self.get_host_var(f'auth__.config.getent.{section}.database', ''))
            
            if blank(db_name):
                if blank(auth_conf):
                    from ansible_collections.aybarsm.all.plugins.module_utils.roles.constants.auth import CONF as AUTH_CONF
                    auth_conf = self.build_role_vars(AUTH_CONF['vars'], role='auth')
                
                db_name = str(data_get(f'config.getent.{section}.database', {}))
            
            if blank(db_name):
                continue
                
            fact_name = Str.start(db_name, 'getent_')
            ret[section] = Convert.from_getent(dict(self.get_host_var(f'ansible_facts.{fact_name}', {})), src=section) #type: ignore[assignment]

        return ret
    
    def _push_action(self, key: str, item: t.Any) -> None:
        key = Str.strip(key, None, '.', '_meta', '.', 'actions', '.')
        key = f'_meta.actions.{key}'
        final = list(data_get(self.ret, key, []))
        final.extend(list(data_get(self.combine, key, [])))
        final.append(item)
        data_set(self.combine, key, final)