from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.errors import UnsupportedError
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def main():
    swagger = AnsibleModuleSwagger(
        param_docs_url = 'url_docs',
        param_base_url = 'url_base',
        param_request_method = 'request_method',
        param_request_path = 'request_path',
        param_request_params = 'request_params',
        param_ignore_docs_cache = 'ignore_docs_cache',
        default_module_arguments = {
            'supports_check_mode': False
        },
        env_fallback_docs_url = 'PDNS_API_DOCS_URL',
        env_fallback_base_url = 'PDNS_API_BASE_URL',
        env_fallback_ignore_docs_cache = 'PDNS_API_IGNORE_DOCS_CACHE',
    )

    module = AnsibleModule(**swagger.get_initial_module_arguments())
    # module = AnsibleModule(**swagger.get_final_module_arguments(module))

    # module.exit_json(**swagger.resolver.make_result(module))

    resp = swagger.get_final_module_arguments(module)
    module.exit_json(**{'changed': False, 'response': resp})
    # module.exit_json(**{'changed': False, 'response': resp['argument_spec']['zone_struct']})

if __name__ == '__main__':
    main()