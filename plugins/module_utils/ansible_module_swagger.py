from ansible.module_utils.basic import AnsibleModule, env_fallback


class ApiSwagger:
    def __init__(
            self, 
            param_docs_url, 
            param_base_url, 
            param_request_method, 
            param_request_path, 
            default_module_arguments = {},
            env_fallback_docs_url = None, 
            env_fallback_base_url = None
        ):
        self.config = {
            'module': {
                'defaults': default_module_arguments,
            },
            'params': {
                'docs_url': param_docs_url,
                'base_url': param_base_url,
                'request_method': param_request_method,
                'request_path': param_request_path,
            },
            'param_env_fallbacks': {
                'docs_url': env_fallback_docs_url,
                'base_url': env_fallback_base_url,
            }
        }

    def get_base_module(self):
        module_args = self.config.module.defaults.copy()
        if 'argument_spec' not in module_args:
            module_args['argument_spec'] = {}

        for arg in ['docs_url', 'base_url']:
            module_args['argument_spec'][self.config.params[arg]] = dict(type='str', required=True)
            if self.config.param_env_fallbacks[arg]:
                module_args['argument_spec'][self.config.params[arg]]['fallback'] = (env_fallback, [self.config.param_env_fallbacks[arg]])

        module_args['argument_spec'][self.config.params.request_method] = dict(type='str', required=True, choices=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'])
        module_args['argument_spec'][self.config.params.request_path] = dict(type='str', required=True)

        return AnsibleModule(**module_args)
