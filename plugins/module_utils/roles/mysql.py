### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Mysql(Role):
    def _resolve_my_cnf_entry(self, key: str, val: t.Any) -> str:
        key = str(key).strip()

        if val == True:
            return f'{key} = ON'
        elif val == False:
            return f'{key} = OFF'
        elif val == None:
            return key
        elif isinstance(val, str) and ',' in val:
            val = Str.wrap(str(val), '"', '"')
        elif not isinstance(val, int):
            val = str(val)
        
        return f'{key} = {val}'
        
    def resolve_my_cnf(self) -> None:
        conf_mysqld = dict(self.get_host_var('mysql__my_cnf.mysqld', {}))
        conf_mysqldump = dict(self.get_host_var('mysql__my_cnf.mysqldump', {}))
        mysqld = []
        mysqldump = []

        for key, val in conf_mysqld.items():
            mysqld.append(self._resolve_my_cnf_entry(key, val))
        
        for key, val in conf_mysqldump.items():
            mysqldump.append(self._resolve_my_cnf_entry(key, val))
        
        self.ret['mysqld'] = list(sorted(mysqld))
        self.ret['mysqldump'] = list(sorted(mysqldump))
