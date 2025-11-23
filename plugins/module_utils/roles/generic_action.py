from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager

class GenericAction(RoleManager):
    def _get_validation_schema_operation(self, args, vars)-> dict:
        return {}