from ansible.module_utils.basic import AnsibleModule, _load_params
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def powerdns_api_swagger_config():
    return {
        'default_arguments': {
            'supports_check_mode': False,
            'add_file_common_args': False,
        },
        'env_fallbacks': {
            'url_base': 'PDNS_API_URL_BASE',
            'validate_certs': 'PDNS_API_VALIDATE_CERTS',
            'docs_url': 'PDNS_API_DOCS_URL',
            'docs_file': 'PDNS_API_DOCS_FILE',
            'docs_cache_expires': 'PDNS_API_DOCS_CACHE_EXPIRES',
            'docs_validate_certs': 'PDNS_API_DOCS_VALIDATE_CERTS',
            'api_key': 'PDNS_API_API_KEY',
            'url_username': 'PDNS_API_USERNAME',
            'url_password': 'PDNS_API_PASSWORD',
        },
    }

def main():
    swagger = AnsibleModuleSwagger(powerdns_api_swagger_config())
    
    module_args = swagger.arguments()
    module = AnsibleModule(**module_args)
    
    ret = swagger.make_result(module)
    module.exit_json(**{'result': ret})

if __name__ == '__main__':
    main()