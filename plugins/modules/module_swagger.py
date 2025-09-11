from ansible.module_utils.basic import AnsibleModule, env_fallback
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def main():
    module = AnsibleModule(
        argument_spec = dict(
            api_docs_url=dict(type='str', required=True, fallback=(env_fallback, ['API_DOCS_URL'])),
            api_base_url=dict(type='str', required=True, fallback=(env_fallback, ['API_BASE_URL'])),
            request_method=dict(type='str', required=True, choices=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']),
            request_path=dict(type='str', required=True),
        ),
        supports_check_mode=False
    )

    module = AnsibleModule(
        argument_spec = dict(
            api_docs_url=dict(type='str', required=True),
            api_base_url=dict(type='str', required=True),
            comolokko=dict(type='str', required=True),
        ),
        supports_check_mode=False
    )

    result = {"changed": False}
    result['response'] = 'hah'

    module.exit_json(**result)

if __name__ == '__main__':
    main()