### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils import App
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        args = self._task.args.copy()
        commands = args.get('commands', [])

        out={}

        path_temp = self._make_tmp_path()
        # path_temp = '/home/blrm/.ansible/tmp/ansible-tmp-1767290471.894238-52225-161062959481402/'
        path_script = App.Utils.Fs.Path.join(path_temp, 'concurrent.sh')
        # path_move = f'/home/blrm/ansible.cmd_{App.Factory.ts('LONG_SAFE')}.sh'
        # path_move = f'/home/blrm/ansible.cmd.sh'
        script_content = App.Convert.To.Process.concurrent_sh(path_temp, commands)
        self._transfer_data(remote_path=path_script, data=script_content)
        # self._connection._shell.chmod([path_script], '+x')
        # chmod = self._connection._shell.chmod([path_script], '+x')
        # chmod = self._remote_chmod([path_script], mode='+x')
        # out = self._low_level_execute_command(f'chmod +x {path_script}; cp -rp {path_script} {path_move}')
        out = self._low_level_execute_command(f'chmod +x {path_script}; {path_script}')

        # module_exec = self._execute_module(
        #     module_name='ansible.builtin.shell', 
        #     module_args={'cmd': 'echo "OK"'},
        #     task_vars=task_vars,
        # )

        # out = self._low_level_execute_command(cmd)
        

        # return {'result': {'cmd': cmd, 'out': out}}
        return {'result': {'out': out}}