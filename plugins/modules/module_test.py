from ansible.module_utils.basic import AnsibleModule
# from ansible_collections.aybarsm.all.plugins.module_utils.tools.jinja import Jinja
# from ..module_utils.tools.jinja import Jinja
# from ansible_collections.aybarsm.all.plugins.module_utils.util_test import is_ansible_undefined
# from ansible.plugins.test.core import test_undefined
import sys

def main():
    # jinja = Jinja()
    testme = ''
    module = AnsibleModule(argument_spec = {'test_me': {'type': 'str', 'required': True}})
    # module.exit_json(**{'response': {'loaded': jinja.loaded(), 'errors': jinja.errors()}})
    # module.exit_json(**{'response': test_undefined(testme)})
    module.exit_json(**{'response': {'sys_path': sys.path}})

if __name__ == '__main__':
    main()
