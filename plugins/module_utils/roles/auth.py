### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    data_get, data_set, data_combine, blank, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Auth(Role):
    def init(self) -> None:
        cache = self.build_role_vars()
        self.__resolve_getent_init(cache)
        self.cache.set('', data_combine(self.combine, cache, recursive=True))
    
    def __resolve_getent_init(self, role_vars: t.Mapping[str, t.Any]) -> None:
        action_force = data_get(role_vars, 'getent_force', None) == True
        
        for section, default in {'user': 'passwd', 'group': 'group'}.items():
            db_name = data_get(role_vars, f'config.getent.{section}.database', default)
            fact_name = Str.start(db_name, 'getent_')
            data_set(self.combine, f'config.getent.{section}.fact', fact_name)
            section_action = action_force or blank(dict(self.get_host_var(f'ansible_facts.{fact_name}', {}, strict=True)))
            data_set(self.combine, f'_meta.actions.getent.{section}', section_action)
    
    def resolve_getent(self) -> None:
        for section in ['user', 'group']:
            fact_name = data_get(self.ret, f'config.getent.{section}.fact', None)
            
            if blank(fact_name):
                data_set(self.ret, f'getent.{section}', {})
                continue
            
            facts = dict(self.get_host_var(f'ansible_facts.{fact_name}', {}, strict=True))

            if blank(facts):
                data_set(self.ret, f'getent.{section}', {})
                continue

            data_set(
                self.ret, 
                f'getent.{section}', 
                Convert.from_getent(facts, src=section) #type: ignore[assignment]
            )
    