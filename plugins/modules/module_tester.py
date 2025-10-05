from __future__ import annotations
from ansible.module_utils.basic import AnsibleModule

def main():
    arg_spec = {
        'test_me': {'type': 'str', 'required': True}
    }
    
    module = AnsibleModule(argument_spec=arg_spec)

    ret = {
        'response': {
            'keys_globals': keys_globals,
            'keys_locals': keys_locals,
            # 'local_keys': list(locals().keys()),
            # 'env': dict(os.environ),
            # 'module': os.getpid(),
            # 'retrieved': module.params.get('test_me', 'N/A'),
            # 'env': os.environ.get('AYBARSM_ENV', 'N/A'),
        }
    }
    module.exit_json(**ret)

if __name__ == '__main__':
    main()