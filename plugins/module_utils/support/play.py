### BEGIN: Imports
import typing as t
import typing_extensions as te
import dataclasses as dt
from ansible_collections.aybarsm.all.plugins.module_utils.support.plugin import Plugin
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    blank, sentinel, data_set, to_list, 
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Play(Plugin):
    def play_vars(self) -> None:
        self.ret = sentinel().play_vars(self.vars)

    def batch_if(self) -> None:
        outer = ModeMatch.make(self.get_arg('config.match', 'any'))
        conds = dict(self.get_arg('config.conds', {}))
        
        self.err_if(
            blank(conds),
            'No conditions provided for batch_if'
        )

        ret = None
        
        for host in self.get_play_batch():
            for key, val in conds.items():
                current = self.get_host_var(key, sentinel().UNSET, host=host, strict=True)
                res = outer.early(current == val)
                
                if res != None:
                    ret = res
                    break
            
            if ret != None:
                break
        
        if ret == None:
            ret = outer.final()
        
        self.ret_using = lambda ret_=ret: ret_
    
    def batch_get(self) -> None:
        keys = set(to_list(self.get_arg('config.keys', [])))
        default_missing = self.get_arg('config.default_missing', None)
        as_list = self.get_arg('config.as_list', False) == True
        
        self.err_if(
            blank(keys),
            'No keys provided for batch_get'
        )
        
        ret_list = []

        for host in self.get_play_batch():
            for key_ in keys:
                val = self.get_host_var(key_, default_missing, host=host, strict=True)
                if as_list:
                    ret_list.append(val)
                else:
                    data_set(self.ret, f'{host}.{key_}', val)

        if as_list:
            self.ret_using = lambda: ret_list
        
        