from __future__ import annotations
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.generic_action import GenericAction

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = GenericAction(self._task.args.copy(), task_vars, self) #type: ignore

        return {'result': list(action.host_vars.keys())}

        # action._set('ret.misc', {
        #     'lookup': {
        #         'env': {
        #             'user': action._lookup('ansible.builtin.env', 'USER', default='UNKNOWN'),
        #             'group': action._lookup('ansible.builtin.env', 'GROUP', default='UNKNOWN'),
        #         }
        #     },
        #     'os': {
        #         'uid': Helper.get_uid(),
        #         'uname': Helper.get_uname(),
        #         'gid': Helper.get_gid(),
        #         'gname': Helper.get_gname(),
        #     }
        # })

        # passphrase = action._template(action.vars('_s_blrm_tls_server_private_key_passphrase'))
        # file_path = '/Users/aybarsm/PersonalSync/Coding/ansible/blrm/data/crypto/server.pve7.key.pem'
        # file_content = action._lookup('file', file_path, flat_ret=True)
        # dest_path = Helper.path_tmp('server.pve7.key.pem')
        # # dest_path = '/Users/aybarsm/PersonalSync/Coding/ansible/blrm/dev/server.pve7.key.pem'

        # module_kwargs = {
        #     'module_name': 'community.crypto.openssl_privatekey_convert',
        #     'module_args': {
        #         'src_content': file_content,
        #         'src_passphrase': passphrase,
        #         'dest_path': dest_path,
        #         'format': 'pkcs1',
        #         'mode': '0600',
        #         'owner': Helper.get_uname(),
        #         'group': Helper.get_gname(),
        #     }
        # }

        # module_result = action._exec_module(**module_kwargs)
        # action._set('ret.convert_result', module_result)
        # cert_key_unlocked = Helper.fs_get(module_result['invocation']['module_args']['dest_path'])
        # cert_key_unlocked = cert_key_unlocked.strip()
        # Helper.fs_delete(module_result['invocation']['module_args']['dest_path'])
        
        # file_path = '/Users/aybarsm/PersonalSync/Coding/ansible/blrm/data/crypto/server.pve7.chain.pem'
        # file_content = Helper.fs_get(file_path)
        # cert_info = action._exec_module(**{
        #     'module_name': 'community.crypto.x509_certificate_info',
        #     'module_args': {
        #         'content': file_content
        #     }
        # })

        # action._set('ret.cert_info', cert_info)

        # file_path = '/Users/aybarsm/PersonalSync/Coding/ansible/blrm/data/crypto/server.pve7.key.pem'
        # # file_content = Helper.fs_get(file_path)
        # file_content = action._lookup('file', file_path, flat_ret=True)
        
        # key_info_args = {
        #     'module_name': 'community.crypto.openssl_privatekey_info',
        #     'module_args': {
        #         'content': file_content,
        #         'return_private_key_data': True,
        #         'passphrase': passphrase,
        #     }
        # }
        # key_info = action._exec_module(**key_info_args)

        # action._set('ret.key_info', key_info)

        # cert_pub_key = str(cert_info['public_key']).strip()
        # key_pub_key = str(key_info['public_key']).strip()
        # action._set('ret.valid_pub_keys', cert_pub_key == key_pub_key)

    
        # return action.get_result()