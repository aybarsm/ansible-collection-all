from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.errors import UnsupportedError
from ansible_collections.aybarsm.all.plugins.module_utils.ansible_module_swagger import AnsibleModuleSwagger

def main():
    swagger = AnsibleModuleSwagger(
        default_arguments = {
            'supports_check_mode': False
        },
        env_fallbacks = {
            'url_docs': 'PDNS_API_URL_DOCS',
            'url_base': 'PDNS_API_URL_BASE',
            'ignore_docs_cache': 'PDNS_API_IGNORE_DOCS_CACHE'
        },
    )

    module = AnsibleModule(**swagger.get_module_arguments())
    # module = AnsibleModule(**swagger.get_final_module_arguments(module))

    module.exit_json(**{'change': False, 'response': 'hah'})

if __name__ == '__main__':
    main()