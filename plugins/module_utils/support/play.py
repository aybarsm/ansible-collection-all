### BEGIN: Imports
import typing as t
import typing_extensions as te
import dataclasses as dt
from ansible_collections.aybarsm.all.plugins.module_utils.support.plugin import Plugin
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import blank, raise_if, sentinel
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Play(Plugin):
    def batch_if(self) -> None:
        outer = ModeMatch.make(self.get_arg('config.match', 'any'))
        conds = dict(self.get_arg('config.conds', {}))
        
        raise_if(
            blank(conds),
            'No conditions provided for batch_if'
        )

        ret = None
        
        for host in self.get_play_batch():
            for key, val in conds.items():
                res = outer.early(self.get_host_var(key, sentinel().UNSET, host=host) == val)
                
                if res != None:
                    ret = res
                    break
            
            if ret != None:
                break
        
        if ret == None:
            ret = outer.final()

        self.ret = {'batch_if': ret}