from ansible_collections.aybarsm.all.plugins.module_utils.swagger import Swagger
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

def powerdns_api(config = {}):
    defaults = {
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
        #     'url_username': 'PDNS_API_USERNAME',
        #     'url_password': 'PDNS_API_PASSWORD',
        # },
    }

    config = Filter.combine(defaults, config, recursive = True, list_merge = 'replace')

    return Swagger(config)