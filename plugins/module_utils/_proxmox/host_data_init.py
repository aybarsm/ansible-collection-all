from typing import Iterable, Optional, Mapping
import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Utils, Validate

class HostDataInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        host = self.role.host()
        self.role.ret.set('host', host)

        # inventory = self.role._action_module._task._variable_manager._inventory
        # host_inventory = inventory.get_host(host)

        

        # for group in host_inventory.get_groups():
        #     group_name = group.name
        #     group_vars = group.get_vars()
        #     self.role.ret.set(f'group.{group_name}', group_vars)
            

        # Utils.dump(inventory.get_groups_dict())
        # for group in inventory.get_host(host).get_groups():
        #     Utils.dump(group.vars[''])

        # inventory_host = inventory.get_host(host)
        # self.role.ret.set('inventory_host', Convert.to_text(inventory_host.get_groups()))
        # module = self.role._exec_module(module_name='ansible.builtin.host_group_vars')
        # self.role.ret.set('module', module)
        # inventory = self.role._action_module._variable_manager._inventory
        # group_vars = self.role._exec_module()
        # self.role.ret.set('groups_common', self.role._template(self.role.vars('groups', {})))
        # self.role.ret.set('groups_host', self.role._template(self.role.host_vars(host, 'groups', {})))
        # self.role.ret.set('groups_common', self.role._template(self.role.vars('host_group_vars', {})))
        # self.role.ret.set('groups_host', self.role._template(self.role.host_vars(host, 'host_group_vars', {})))
        # vars_all = Convert.from_yaml(Convert.to_text(self.role.vars()))
        # pve_cluster_keys = Data.where(
        #     list(Data.dot(vars_all).keys()),
        #     # list(Data.dot(self.role.vars()).keys()),
        #     lambda entry: Validate.str_starts(entry, 'proxmox__pve_cluster') or Validate.str_contains(entry, '.proxmox__pve_cluster'),
        #     default=[]
        # )
        # for key_ in pve_cluster_keys:
        #     if Validate.str_starts(key_, 'proxmox__pve_cluster'):
        #         var_key = 'proxmox__pve_cluster'
        #     else:
        #         var_key = Str.before(key_, '.proxmox__pve_cluster') + '.proxmox__pve_cluster'
            
        #     self.role.ret.set(f'keys_common.{var_key}', self.role._template(Data.get(vars_all, var_key)))
        
        # vars_all = Convert.from_yaml(Convert.to_text(self.role.host_vars(host, '', {})))
        # pve_cluster_keys = Data.where(
        #     list(Data.dot(vars_all).keys()),
        #     # list(Data.dot(self.role.vars()).keys()),
        #     lambda entry: Validate.str_starts(entry, 'proxmox__pve_cluster') or Validate.str_contains(entry, '.proxmox__pve_cluster'),
        #     default=[]
        # )
        # for key_ in pve_cluster_keys:
        #     if Validate.str_starts(key_, 'proxmox__pve_cluster'):
        #         var_key = 'proxmox__pve_cluster'
        #     else:
        #         var_key = Str.before(key_, '.proxmox__pve_cluster') + '.proxmox__pve_cluster'
            
        #     self.role.ret.set(f'keys_host.{var_key}', self.role._template(Data.get(vars_all, var_key)))

            # self.role.ret.set(f'keys_common.{var_key}', self.role._template(self.role.vars(var_key)))
        

        # self._resolve_host_role_cfg(host)
        # self._resolve_host_role_var_types(host)
    
    def _resolve_host_role_cfg(self, host: str)-> None:
        host_role_vars = list(set(Data.where(
            list(self.role.host_vars(host=host, default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))

        default_role_vars = list(set(Data.where(
            list(self.role.vars(default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))

        for role_var in set(host_role_vars + default_role_vars):
            cfg_key = Str.chop_start(role_var, 'proxmox__')
            
            if self.role.host_vars_has(host, role_var):
                cfg_val = self.role.host_vars(host, role_var)
            else:
                cfg_val = self.role.vars(role_var)

            self.role.ret.set(
                f'cfg.{cfg_key}',
                self.role._resolve_role_var_type(cfg_key, self.role._template(cfg_val))
            )