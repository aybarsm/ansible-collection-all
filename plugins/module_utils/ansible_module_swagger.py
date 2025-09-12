import json, os, tempfile, random, string, base64
from ansible.module_utils.basic import env_fallback
from ansible.module_utils.urls import open_url

class AnsibleModuleSwaggerArgumentSpecBuilder:
    def __init__(self, swagger, request_method, request_path):
        self.swagger = swagger
        self.request_method = request_method.upper()
        self.request_path = request_path

        if self.request_path not in self.swagger.get('paths', {}):
            raise ValueError(f"Path {self.request_path} not found in Swagger docs")

        if self.request_method.lower() not in self.swagger['paths'][self.request_path]:
            raise ValueError(f"Method {self.request_method} not found for path {self.request_path}")

        self.operation = self.swagger['paths'][self.request_path][self.request_method.lower()]
        self.argument_spec = {}
        self.has_file_common_args = False
        self.path_params = []
        self.query_params = []
        self.header_params = []
        self.form_params = []
        self.body_param = None
        self.auth_groups = []

    def _get_ansible_type(self, swagger_type):
        type_map = {
            'string': 'str',
            'integer': 'int',
            'boolean': 'bool',
            'number': 'float',
            'array': 'list',
            'object': 'dict',
            'file': 'path'
        }
        return type_map.get(swagger_type, 'str')

    def _build_schema_spec(self, schema, required=False, description=''):
        spec = {
            'type': 'dict',
            'required': required,
            'description': description,
            'options': {}
        }

        if '$ref' in schema:
            ref = schema['$ref'].lstrip('#/definitions/')
            schema = self.swagger.get('definitions', {}).get(ref, {})

        if schema.get('type') == 'object':
            properties = schema.get('properties', {})
            required_props = schema.get('required', [])
            for prop_name, prop in properties.items():
                prop_required = prop_name in required_props
                prop_desc = prop.get('description', '')
                prop_spec = self._build_property_spec(prop, prop_required, prop_desc)
                spec['options'][prop_name] = prop_spec
        return spec

    def _build_property_spec(self, prop, required, description):
        p_type = prop.get('type', 'string')
        if p_type == 'object':
            return self._build_schema_spec(prop, required, description)
        elif p_type == 'array':
            items = prop.get('items', {})
            item_type = items.get('type', 'string')
            elements = self._get_ansible_type(item_type)
            sub_spec = {
                'type': 'list',
                'required': required,
                'description': description,
                'elements': elements
            }
            if '$ref' in items or item_type == 'object':
                sub_spec['elements'] = 'dict'
                sub_spec['options'] = self._build_schema_spec(items, False, '').get('options', {})
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
        else:
            sub_spec = {
                'type': self._get_ansible_type(p_type),
                'required': required,
                'description': description,
            }
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec

    def build_argument_spec(self):
        parameters = self.operation.get('parameters', [])
        for param in parameters:
            if '$ref' in param:
                ref = param['$ref'].lstrip('#/parameters/')
                param = self.swagger.get('parameters', {}).get(ref, {})
            name = param.get('name')
            in_ = param.get('in')
            required = param.get('required', False)
            description = param.get('description', '')
            if 'schema' in param and in_ == 'body':
                self.body_param = name
                self.argument_spec[name] = self._build_schema_spec(param['schema'], required, description)
            else:
                p_type = param.get('type', 'string')
                ansible_type = self._get_ansible_type(p_type)
                if p_type == 'file':
                    self.has_file_common_args = True
                spec = {
                    'type': ansible_type,
                    'required': required,
                    'description': description,
                }
                if 'default' in param:
                    spec['default'] = param['default']
                if 'enum' in param:
                    spec['choices'] = param['enum']
                if p_type == 'array':
                    items = param.get('items', {})
                    spec['elements'] = self._get_ansible_type(items.get('type', 'string'))
                self.argument_spec[name] = spec

            if in_ == 'path':
                self.path_params.append(name)
            elif in_ == 'query':
                self.query_params.append(name)
            elif in_ == 'header':
                self.header_params.append(name)
            elif in_ == 'formData':
                self.form_params.append(name)

        # Handle security
        security = self.operation.get('security', self.swagger.get('security', []))
        auth_required = bool(security)
        multiple_auth = len(security) > 1 if security else False
        security_defs = self.swagger.get('securityDefinitions', {})
        for sec in security:
            for scheme_name in sec:
                if scheme_name not in security_defs:
                    continue
                scheme = security_defs[scheme_name]
                group = []
                if scheme['type'] == 'apiKey':
                    key_name = scheme['name']
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'API key for authentication'
                    }
                    group.append(key_name)
                    if scheme['in'] == 'header':
                        self.header_params.append(key_name)
                    elif scheme['in'] == 'query':
                        self.query_params.append(key_name)
                elif scheme['type'] == 'basic':
                    self.argument_spec['username'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'description': 'Username for basic authentication'
                    }
                    self.argument_spec['password'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'Password for basic authentication'
                    }
                    group.extend(['username', 'password'])
                elif scheme['type'] == 'oauth2':
                    key_name = 'access_token'
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'OAuth access token for authentication'
                    }
                    group.append(key_name)
                    self.header_params.append('Authorization')
                if group:
                    self.auth_groups.append(group)

        return {
            'argument_spec': self.argument_spec,
            'mutually_exclusive': [],
            'required_together': [],
            'required_one_of': self.auth_groups if len(self.auth_groups) > 1 else [],
            'add_file_common_args': self.has_file_common_args,
            'required_if': [],
            'required_by': {},
        }



class AnsibleModuleSwagger:
    def __init__(
            self, 
            param_docs_url, 
            param_base_url, 
            param_request_method, 
            param_request_path, 
            param_ignore_docs_cache = None,
            default_module_arguments = {},
            env_fallback_docs_url = None, 
            env_fallback_base_url = None,
            env_fallback_ignore_docs_cache = None,
        ):
        self.cache_path = os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json")
        self.cache = {}
        self.module_defaults = default_module_arguments
        self.param_docs_url = param_docs_url
        self.param_base_url = param_base_url
        self.param_request_method = param_request_method
        self.param_request_path = param_request_path
        self.param_ignore_docs_cache = param_ignore_docs_cache
        self.env_fallback_docs_url = env_fallback_docs_url
        self.env_fallback_base_url = env_fallback_base_url
        self.env_fallback_ignore_docs_cache = env_fallback_ignore_docs_cache

        self.module_args_initial = {}
        self.module_args_final = {}

        self.swagger = {}
        self.spec_builder = None

    def get_initial_module_arguments(self):
        if self.module_args_initial:
            return self.module_args_initial
            
        module_args = self.module_defaults.copy()
        if 'argument_spec' not in module_args:
            module_args['argument_spec'] = {}

        module_args['argument_spec'][self.param_docs_url] = dict(type='str', required=True)
        if self.env_fallback_docs_url:
            module_args['argument_spec'][self.param_docs_url]['fallback'] = (env_fallback, [self.env_fallback_docs_url])
        
        module_args['argument_spec'][self.param_base_url] = dict(type='str', required=True)
        if self.env_fallback_base_url:
            module_args['argument_spec'][self.param_base_url]['fallback'] = (env_fallback, [self.env_fallback_base_url])

        module_args['argument_spec'][self.param_ignore_docs_cache] = dict(type='bool', required=False, default=False)
        if self.env_fallback_ignore_docs_cache:
            module_args['argument_spec'][self.param_ignore_docs_cache]['fallback'] = (env_fallback, [self.env_fallback_ignore_docs_cache])

        module_args['argument_spec'][self.param_request_method] = dict(type='str', required=True, choices=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'])
        module_args['argument_spec'][self.param_request_path] = dict(type='str', required=True)

        self.module_args_initial = module_args.copy()

        return self.module_args_initial
    
    def get_final_module_arguments(self, module):
        if 'final' in self.module_args_final:
            return self.module_args_final

        if not self._is_ignore_cache(module):
            self.cache = self._get_cache()
            if self._request_has_cache(module):
                self.swagger = self.cache[self._get_api_url_docs(module)]

        if not self.swagger:
            self.swagger = self._load_swagger_from_url(module)
        
        self.spec_builder = AnsibleModuleSwaggerArgumentSpecBuilder(
            self.swagger,
            self._get_request_method(module),
            self._get_request_path(module),
        )
        
        # self.operation = self.__get_operation(module)

        # module_args = self.module_args_initial.copy()

        # self.module_args_final = module_args.copy()

        self._save_cache()

        return self.spec_builder.build_argument_spec()

    def _get_cache(self):
        if os.path.exists(self.cache_path):
            with open(self.cache_path) as f:
                return json.load(f)
        
        return {}

    def _save_cache(self):
        if not self.cache:
            return
        
        with open(self.cache_path, "w") as f:
            json.dump(self.cache, f)

    def _is_ignore_cache(self, module):
        return module.params[self.param_ignore_docs_cache]
    
    def _get_api_url_docs(self, module):
        return module.params[self.param_docs_url]
    
    def _get_api_url_base(self, module):
        return module.params[self.param_base_url]

    def _get_request_method(self, module):
        return module.params[self.param_request_method].lower()
    
    def _get_request_path(self, module):
        return module.params[self.param_request_path]
    
    def _request_has_cache(self, module):
        docs_url = self._get_api_url_docs(module)
        req_path = self._get_request_path(module)
        req_method = self._get_request_method(module)
        
        return (
            self.cache 
            and docs_url in self.cache
            and req_path in self.cache[docs_url].get('paths', {})
            and req_method in self.cache[docs_url]['paths'][req_path]
        )
    
    def _load_swagger_from_url(self, module):
        try:
            resp = open_url(self._get_api_url_docs(module))
            swagger = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise RuntimeError(f"Failed to fetch Swagger docs: {str(e)}")
        
        req_path = self._get_request_path(module)

        if req_path not in swagger.get('paths', {}):
            raise ValueError(f"Path {req_path} not found in Swagger docs")
        
        req_method = self._get_request_method(module)

        if req_method not in swagger['paths'][req_path]:
            raise ValueError(f"Method {req_method} not found for path {req_path}")
        
        return swagger
    
    def __get_operation(self, module):
        req_path = self._get_request_path(module)
        req_method = self._get_request_method(module)

        return self.swagger['paths'][req_path][req_method]

    def _get_ansible_type(self, swagger_type):
        type_map = {
            'string': 'str',
            'integer': 'int',
            'boolean': 'bool',
            'number': 'float',
            'array': 'list',
            'object': 'dict',
            'file': 'path'
        }
        return type_map.get(swagger_type, 'str')

    def _build_argument_spec(self):
        parameters = self.operation.get('parameters', [])
        for param in parameters:
            if '$ref' in param:
                ref = param['$ref'].lstrip('#/parameters/')
                param = self.swagger.get('parameters', {}).get(ref, {})
            name = param.get('name')
            in_ = param.get('in')
            required = param.get('required', False)
            description = param.get('description', '')
            if 'schema' in param and in_ == 'body':
                self.body_param = name
                self.argument_spec[name] = self._build_schema_spec(param['schema'], required, description)
            else:
                p_type = param.get('type', 'string')
                ansible_type = self._get_ansible_type(p_type)
                if p_type == 'file':
                    self.has_file_common_args = True
                spec = {
                    'type': ansible_type,
                    'required': required,
                    'description': description,
                }
                if 'default' in param:
                    spec['default'] = param['default']
                if 'enum' in param:
                    spec['choices'] = param['enum']
                if p_type == 'array':
                    items = param.get('items', {})
                    spec['elements'] = self._get_ansible_type(items.get('type', 'string'))
                self.argument_spec[name] = spec

            if in_ == 'path':
                self.path_params.append(name)
            elif in_ == 'query':
                self.query_params.append(name)
            elif in_ == 'header':
                self.header_params.append(name)
            elif in_ == 'formData':
                self.form_params.append(name)

        # Handle security
        security = self.operation.get('security', self.swagger.get('security', []))
        auth_required = bool(security)
        multiple_auth = len(security) > 1 if security else False
        security_defs = self.swagger.get('securityDefinitions', {})
        for sec in security:
            for scheme_name in sec:
                if scheme_name not in security_defs:
                    continue
                scheme = security_defs[scheme_name]
                group = []
                if scheme['type'] == 'apiKey':
                    key_name = scheme['name']
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'API key for authentication'
                    }
                    group.append(key_name)
                    if scheme['in'] == 'header':
                        self.header_params.append(key_name)
                    elif scheme['in'] == 'query':
                        self.query_params.append(key_name)
                elif scheme['type'] == 'basic':
                    self.argument_spec['username'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'description': 'Username for basic authentication'
                    }
                    self.argument_spec['password'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'Password for basic authentication'
                    }
                    group.extend(['username', 'password'])
                elif scheme['type'] == 'oauth2':
                    key_name = 'access_token'
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'OAuth access token for authentication'
                    }
                    group.append(key_name)
                    self.header_params.append('Authorization')
                if group:
                    self.auth_groups.append(group)

    def _build_property_spec(self, prop, required, description):
        p_type = prop.get('type', 'string')
        if p_type == 'object':
            return self._build_schema_spec(prop, required, description)
        elif p_type == 'array':
            items = prop.get('items', {})
            item_type = items.get('type', 'string')
            elements = self._get_ansible_type(item_type)
            sub_spec = {
                'type': 'list',
                'required': required,
                'description': description,
                'elements': elements
            }
            if '$ref' in items or item_type == 'object':
                sub_spec['elements'] = 'dict'
                sub_spec['options'] = self._build_schema_spec(items, False, '').get('options', {})
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
        else:
            sub_spec = {
                'type': self._get_ansible_type(p_type),
                'required': required,
                'description': description,
            }
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
    
    def _build_multipart_data(self, fields, files):
        boundary = '----' + ''.join(random.choice(string.ascii_letters + string.digits) for i in range(32))
        lines = []
        for key, value in fields.items():
            lines.extend([
                '--' + boundary,
                f'Content-Disposition: form-data; name="{key}"',
                '',
                str(value)
            ])
        for key, filename in files.items():
            filename_base = os.path.basename(filename)
            with open(filename, 'rb') as f:
                file_content = f.read()
            lines.extend([
                '--' + boundary,
                f'Content-Disposition: form-data; name="{key}"; filename="{filename_base}"',
                'Content-Type: application/octet-stream',
                '',
                file_content
            ])
        lines.extend([
            '--' + boundary + '--',
            ''
        ])
        data = b'\r\n'.join(line.encode('utf-8') if isinstance(line, str) else line for line in lines)
        content_type = f'multipart/form-data; boundary={boundary}'
        return data, content_type