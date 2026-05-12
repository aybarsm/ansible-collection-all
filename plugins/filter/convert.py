from __future__ import annotations
### BEGIN: Imports
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class FilterModule(object):
    def filters(self):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        
        return {
            'from_getent': Convert.from_getent,
            'to_lofs': Convert.to_lofs,
            'to_list': Convert.to_list,
            'to_lua': Convert.to_lua,
            'from_lua': Convert.from_lua,
            'to_toml': Convert.to_toml,
            'from_toml': Convert.from_toml,
            'to_mysql_my_cnf_line': Convert.to_mysql_my_cnf_line,
            'to_mysql_my_cnf': Convert.to_mysql_my_cnf,
        }