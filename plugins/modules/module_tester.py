### BEGIN: Imports
from __future__ import annotations
from ansible.module_utils.basic import AnsibleModule
from ansible_collections.aybarsm.all.plugins.module_utils.app import App
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

def main():
    arg_spec = {
        'test_me': {'type': 'str', 'required': True}
    }
    
    module = AnsibleModule(argument_spec=arg_spec)
    data = {
        'deneme': {
            'hebe': {
                'ok': 'asdads'
            }
        }
    }
    ret = {
        'result': {
            # 'deneme_blank': App.Validate.filled(data, 'deneme.hebe.ok')
            'deneme': 'ok',
        }
    }
    
    module.exit_json(**ret)

if __name__ == '__main__':
    main()