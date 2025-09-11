#!/usr/bin/python
# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, print_function
__metaclass__ = type

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.aybarsm.all.plugins.module_utils.powerdnsadmin_api import powerdnsadmin_api as api

def run_module():
    module_args = dict(
        api_url=dict(type='str'),
        api_key=dict(type='str', no_log=True),
        api_verify_ssl=dict(type='bool', default=True),
    )

    result = dict(
        changed=False,
        servers=[],
    )

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True
    )

    if module.check_mode:
        module.exit_json(**result)

    response = api(module, '/servers', method='GET')
    result['servers'] = response
    module.exit_json(**result)

def main():
    run_module()

if __name__ == '__main__':
    main()