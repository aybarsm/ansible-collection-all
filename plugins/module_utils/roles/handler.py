from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.plugin_action import PluginAction

class Handler(PluginAction):
    def __init__(self, args, vars):
        super().__init__(args, vars)
    
    def _get_validation_schema_init(self):
        return {}

