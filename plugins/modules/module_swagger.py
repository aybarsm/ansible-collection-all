from ansible.module_utils.basic import AnsibleModule, _load_params
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def powerdns_api_swagger_config():
    return {
        'default_arguments': {
            'supports_check_mode': False,
            'add_file_common_args': False,
        },
        # 'env_fallbacks': {
        #     'url_base': 'PDNS_API_URL_BASE',
        #     'validate_certs': 'PDNS_API_VALIDATE_CERTS',
        #     'docs_url': 'PDNS_API_DOCS_URL',
        #     'docs_file': 'PDNS_API_DOCS_FILE',
        #     'docs_cache_expires': 'PDNS_API_DOCS_CACHE_EXPIRES',
        #     'docs_validate_certs': 'PDNS_API_DOCS_VALIDATE_CERTS',
        #     'api_key': 'PDNS_API_API_KEY',
        # },
        # 'default_params': {
        #     # 'docs_url': 'https://gist.githubusercontent.com/aybarsm/9213589f323b4b6d667cacc4c0286f7d/raw/a37ca082951a46f4fd1b9d41911e5589089d89fd/pdns_auth.0.0.15.swagger.json',
        # }
    }

def main():
    swagger = AnsibleModuleSwagger(powerdns_api_swagger_config())
    # module = AnsibleModule(argument_spec = {'url_base': {'type': 'str', 'required': True, '_meta': {'env': True}}})
    module_args = swagger.arguments()
    # module_args = swagger.arguments_default()
    module = AnsibleModule(**module_args)
    # module = AnsibleModule(**swagger.arguments())
    ret = swagger.make_result(module)
    # ret = swagger.remap()
    module.exit_json(**{'result': ret})
    # module.exit_json(**{'response': 'hah'})
    # swagger.set_operation(_load_params())
    
    # final_args = swagger.arguments()
    # module = AnsibleModule(**final_args)

    # # raw_params = module._load_params()
    # # module.exit_json(**{'response': raw_params})
    # ret = swagger.make_result()
    # module.exit_json(**{'response': swagger.params()})
    # module.exit_json(**ret)
    
    # # module.exit_json(**{'response': final_args, 'cache_file': swagger.cache_file})
    # # module.exit_json(**{'response': {'method': swagger.method(), 'path': swagger.path()}})
    # # module = AnsibleModule(**final_args)

    # # module.exit_json(**ret)
    # # module = AnsibleModule(**swagger.get_final_module_arguments(module))
    # # module = AnsibleModule(argument_spec = {'url_base': {'type': 'str', 'required': True, '_meta': {'env': True}}})

    # # module.exit_json(**{'change': False, 'response': swagger.get_final_module_arguments(module.params)})
    # # module.exit_json(**{'change': False, 'response': swagger.get_final_module_arguments(module.params)})

    # module.exit_json(**ret)

if __name__ == '__main__':
    main()