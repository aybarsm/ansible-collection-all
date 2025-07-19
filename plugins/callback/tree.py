from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import os, json
from ansible_collections.aybarsm.helper.plugins.common import validate, helper

from ansible.module_utils.common.text.converters import to_native
from ansible.parsing.ajson import AnsibleJSONEncoder
from ansible.plugins.callback import CallbackBase
from ansible.vars.manager import VariableManager
from ansible.parsing.dataloader import DataLoader
from ansible.inventory.manager import InventoryManager

DOCUMENTATION = '''
    name: tree
    callback_type: notification
    requirements:
        - enable in configuration - callbacks_enabled = aybarsm.all.tree (or tree if not using FQCN)
    short_description: Saves task results to JSON files per host and deletes at end
    description:
        - This callback plugin saves the results of every task in the playbook to a JSON file per host after each task runs.
        - Results are consolidated under task names as lists, appending results for tasks with the same name.
        - The file is named `inventory_hostname`.json in the specified directory.
        - When the playbook is completed, the files are deleted.
    options:
        directory:
            description: directory that will contain the per host JSON files. Also set by the C(--tree) option when using adhoc.
            ini:
                - section: aybarsm_all_callback_tree
                  key: directory
            env:
                - name: AYBARSM_ALL_CALLBACK_TREE_DIR
            default: "~/.ansible/aybarsm_all/callback_tree"
            type: path
'''

class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = 'notification'
    CALLBACK_NAME = 'aybarsm.all.tree'
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self, display=None):
        super(CallbackModule, self).__init__(display=display)
        
        self._tree_dir = os.getenv('AYBARSM_ALL_CALLBACK_TREE_DIR', '~/.ansible/aybarsm_all/callback_tree')
        self._tree_data = {}
        self._tree_play = None
        # self._tree_inventory = None
        # self._tree_vm = None
        # self._tree_loader = None
        # self._tree_spec = None
        # self._tree_vm = None
    
    def set_options(self, task_keys=None, var_options=None, direct=None):
        super(CallbackModule, self).set_options(task_keys=task_keys, var_options=var_options, direct=direct)

        self._tree_dir = self.get_option('directory')

    def _process_result(self, result, status):
        host = self.host_label(result)
        task = result._task
        task_name = task.get_name()
        task_role = helper.strBefore(task_name, ':').strip()
        task_register = task.register

        if not validate.strStartsWith(task_role, 'aybarsm.') or validate.blank(task_register):
            return
        
        role_var_prefix = helper.strAfterLast(task_role, '.')
        role_var_watch = ''.join(['__', role_var_prefix, '__callback_tree_watch'])

        vars = self._tree_play.get_variable_manager().get_vars(
            play=self._tree_play,
            host=result._host,
            task=result._task,
        )

        role_watch = helper.toIterable(vars.get(role_var_watch, []))
        if task_register not in role_watch:
            return
        # host_vars = self._tree_vm.get_vars(host=result._host)
        # role_watch = host_vars.get(role_var_watch, [])
        

        # loader = DataLoader()
        # inventory = InventoryManager(loader=loader, sources=self._inventory._sources)
        # _vm = VariableManager(loader=loader, inventory=inventory)
        # host_vars = _vm.get_vars(host=result._host)
        # # host_vars = self._tree_vm.get_vars(host=result._host)
        # role_watch = host_vars.get(role_var_watch, [])

        # _vm = VariableManager(loader=self._tree_playbook.get_loader())
        # variables=_vm.get_vars(
        #     play=self._tree_playbook,
        #     host=result._host,
        #     task=task,
        # )

        # print(variables)

        
        
        # _vm = VariableManager(loader=self._tree_playbook.get_loader())
        # variables=_vm.get_vars(
        #     play=self._tree_playbook,
        #     host=self._diy_play,
        #     task=task,
        #     _hosts = [host]
        #     result=result,
        #     remove_attr_ref_loop=False
        # )
        # print(_vm)
        # role_watch = []
        # if self._vm:
        #     host_vars = self._vm.get_vars(host=result._host, task=result._task)
        #     role_watch = host_vars.get('role_var_watch', [])
        
        # print('Task Role: ' + task_role)
        # print('Task Name: ' + task_name)
        # print('Task Action: ' + task_name)
        # if task.collection:
        #     print('Task Collection: ' + task.collection)

        # task = result._task
        # task_name = task.get_name()
        # if validate.blank(task_name):
        #     task_name = '__UNKNOWN'

        if host not in self._tree_data:
            self._tree_data[host] = []

        self._tree_data[host].append({'task_role': task_role, 'task_register': task_register, 'role_var_prefix': role_var_prefix, 'role_watch': role_watch})
        # if task_name not in self._host_tree_data[host]:
        #     self._host_tree_data[host][task_name] = []

        # res = result._result.copy()
        # res['status'] = status
        # 01: self._host_tree_data[host].append(json.loads(json.dumps(result._result, cls=AnsibleJSONEncoder, indent=4)))
        # self._host_tree_data[host].append(json.loads(json.dumps(task.get_vars(), cls=AnsibleJSONEncoder, indent=4)))

        self._save_to_file(host)

    def _save_to_file(self, host):
        dir_path = os.path.expanduser(self._tree_dir)
        try:
            os.makedirs(dir_path, exist_ok=True)
        except Exception as e:
            self._display.warning(f"Could not create directory {dir_path}: {to_native(e)}")
            return

        file_path = os.path.join(dir_path, f"{host}.json")
        try:
            with open(file_path, 'w') as f:
                json.dump(self._tree_data[host], f, default=str, indent=4)
        except Exception as e:
            self._display.warning(f"Could not write to {file_path}: {to_native(e)}")
    
    def v2_playbook_on_play_start(self, play):
        self._tree_play = play
        # self._tree_vm = play.get_variable_manager()
        # self._tree_play = play
        # if self._tree_inventory is None:
        #     inventory_sources = play.get_variable_manager()._inventory._sources
        #     self._tree_inventory = InventoryManager(loader=self.loader, sources=inventory_sources)
        #     self._tree_vm = VariableManager(loader=self.loader, inventory=self._tree_inventory)
        # if self._tree_inventory is None:
        #     inventory_sources = play.get_variable_manager()._inventory._sources
        #     self._tree_inventory = InventoryManager(loader=self.loader, sources=inventory_sources)
        #     self.variable_manager = VariableManager(loader=self.loader, inventory=self.inventory)

        # self._tree_inventory = InventoryManager(loader=self._loader, sources=self._tree_play.inventory)
        # self._tree_vm = VariableManager(loader=self._loader, inventory=self._tree_inventory)
        

    def v2_playbook_on_include(self, included_file):
        return
    
    def v2_runner_on_failed(self, result, ignore_errors: bool = False) -> None:
        self._process_result(result, 'failed')
    
    def v2_runner_on_ok(self, result) -> None:
        self._process_result(result, 'ok')

    def v2_runner_on_skipped(self, result) -> None:
        self._process_result(result, 'skipped')

    def v2_runner_on_unreachable(self, result) -> None:
        self._process_result(result, 'unreachable')

    def v2_playbook_on_stats(self, stats):
        for host in list(self._tree_data.keys()):
            file_path = os.path.join(os.path.expanduser(self._tree_dir), f"{host}.json")
            # try:
            #     if os.path.exists(file_path):
            #         os.remove(file_path)
            # except Exception as e:
            #     self._display.warning(f"Could not delete {file_path}: {to_native(e)}")
        self._tree_data.clear()