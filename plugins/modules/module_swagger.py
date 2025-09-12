from ansible.module_utils.basic import AnsibleModule
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def main():
    swagger = AnsibleModuleSwagger(
        param_docs_url = 'api_docs_url',
        param_base_url = 'api_base_url',
        param_request_method = 'api_request_method',
        param_request_path = 'api_request_path',
        param_ignore_docs_cache = 'api_ignore_docs_cache',
        default_module_arguments = {
            'supports_check_mode': False
        },
        env_fallback_docs_url = 'PDNS_API_DOCS_URL',
        env_fallback_base_url = 'PDNS_API_BASE_URL',
        env_fallback_ignore_docs_cache = 'PDNS_API_IGNORE_DOCS_CACHE',
    )

    module = AnsibleModule(**swagger.get_initial_module_arguments())
    module = AnsibleModule(**swagger.get_final_module_arguments(module))
    # module = AnsibleModule(**swagger.get_final_module_arguments(module))
    # deneme = swagger.get_final_module_arguments(module)
    # print(repr(swagger.get_final_module_arguments(module)))
    # print()
    # module.exit_json(**swagger.get_result())
    resp = swagger.get_final_module_arguments(module)

    module.exit_json(**{'changed': False, 'response': resp})

if __name__ == '__main__':
    main()