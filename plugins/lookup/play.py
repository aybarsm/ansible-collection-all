### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.lookup import LookupBase
from ansible.plugins.loader import cache_loader
from ansible.errors import AnsibleError
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    data_set, sentinel, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

DOCUMENTATION = """
    name: play
    author: aybarsm
    version_added: "0.0.1"
    short_description: Play - Action
    description:
      - Play Action
    options:
        op:
            description: Operation Name
            required: True
            type: string
        config:
            description: Operation Config
            required: False
            type: dict
"""

RETURN = """
    _dict:
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.play import Play
        
        play: Play = Play(
            args = kwargs.copy(),
            vars = variables.copy(),
            module = self,
        )
        
        return [play.get_result()]