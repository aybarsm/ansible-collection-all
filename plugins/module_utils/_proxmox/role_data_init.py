import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Utils, Validate

class RoleDataInit(Proxmox):
    def role_data_init(self) -> None:
        return