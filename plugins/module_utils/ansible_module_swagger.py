import json, os, tempfile, base64, random, string
from urllib.parse import urlencode
from ansible.module_utils.basic import env_fallback
from ansible.module_utils.urls import open_url, fetch_url
from ansible_collections.aybarsm.all.plugins.module_utils import filters

class AnsibleModuleSwagger:
    def __init__(
            self, 
            param_docs_url, 
            param_base_url, 
            param_request_method, 
            param_request_path, 
            param_request_params,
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
        self.param_request_params = param_request_params
        self.param_ignore_docs_cache = param_ignore_docs_cache
        self.env_fallback_docs_url = env_fallback_docs_url
        self.env_fallback_base_url = env_fallback_base_url
        self.env_fallback_ignore_docs_cache = env_fallback_ignore_docs_cache

        self.module_args_initial = {}
        self.module_args_final = {}

        self.swagger = {}
        self.resolver = None

    def get_initial_module_arguments(self):
        if self.module_args_initial:
            return self.module_args_initial
            
        module_args = self.module_defaults.copy()
        if 'argument_spec' not in module_args:
            module_args['argument_spec'] = {}

        module_args['argument_spec'][self.param_docs_url] = dict(type='str', required=True)
        # if self.env_fallback_docs_url:
        #     module_args['argument_spec'][self.param_docs_url]['fallback'] = (env_fallback, [self.env_fallback_docs_url])
        
        module_args['argument_spec'][self.param_base_url] = dict(type='str', required=True)
        # if self.env_fallback_base_url:
        #     module_args['argument_spec'][self.param_base_url]['fallback'] = (env_fallback, [self.env_fallback_base_url])

        module_args['argument_spec'][self.param_ignore_docs_cache] = dict(type='bool', required=False, default=False)
        # if self.env_fallback_ignore_docs_cache:
        #     module_args['argument_spec'][self.param_ignore_docs_cache]['fallback'] = (env_fallback, [self.env_fallback_ignore_docs_cache])

        
        module_args['argument_spec'][self.param_request_method] = dict(type='str', required=True, choices=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'])
        module_args['argument_spec'][self.param_request_path] = dict(type='str', required=True)
        module_args['argument_spec'][self.param_request_params] = dict(type='dict', required=True)

        self.module_args_initial = module_args.copy()
        
        return self.module_args_initial
    
    def get_final_module_arguments(self, module):
        if 'final' in self.module_args_final:
            return self.module_args_final

        if not self.is_ignore_cache(module):
            self.cache = self._get_cache()
            if self.request_has_cache(module):
                self.swagger = self.cache[self.get_api_url_docs(module)]

        if not self.swagger:
            self.swagger = self._load_swagger_from_url(module)
        
        self.resolver = AnsibleModuleSwaggerResolver(
            self.swagger,
            self.get_api_url_base(module),
            self.get_request_method(module),
            self.get_request_path(module),
        )
        
        self.module_args_final = filters.combine(self.module_args_initial.copy(), self.resolver.build_argument_spec(), recursive = True)

        self._save_cache()

        return self.module_args_final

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

    def is_ignore_cache(self, module):
        return module.params[self.param_ignore_docs_cache]
    
    def get_api_url_docs(self, module):
        return module.params[self.param_docs_url]
    
    def get_api_url_base(self, module):
        return module.params[self.param_base_url]

    def get_request_method(self, module):
        return module.params[self.param_request_method].lower()
    
    def get_request_path(self, module):
        return module.params[self.param_request_path]
    
    def get_operation_hash(self, module):
        return filters.to_md5('|'.join(self.get_api_url_docs(module), self.get_request_method(module), self.get_request_path(module)))
    
    def request_has_cache(self, module):
        docs_url = self.get_api_url_docs(module)
        req_path = self.get_request_path(module)
        req_method = self.get_request_method(module)
        
        return (
            self.cache 
            and docs_url in self.cache
            and req_path in self.cache[docs_url].get('paths', {})
            and req_method in self.cache[docs_url]['paths'][req_path]
        )
    
    def _load_swagger_from_url(self, module):
        try:
            resp = open_url(self.get_api_url_docs(module))
            swagger = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise RuntimeError(f"Failed to fetch Swagger docs: {str(e)}")
        
        req_path = self.get_request_path(module)

        if req_path not in swagger.get('paths', {}):
            raise ValueError(f"Path {req_path} not found in Swagger docs")
        
        req_method = self.get_request_method(module)

        if req_method not in swagger['paths'][req_path]:
            raise ValueError(f"Method {req_method} not found for path {req_path}")
        
        return swagger

class AnsibleModuleSwaggerResolver:
    def __init__(self, swagger, api_base_url, request_method, request_path):
        self.swagger = swagger
        self.api_base_url = api_base_url
        self.request_method = request_method.upper()
        self.request_path = request_path

        if self.request_path not in self.swagger.get('paths', {}):
            raise ValueError(f"Path {self.request_path} not found in Swagger docs")

        if self.request_method.lower() not in self.swagger['paths'][self.request_path]:
            raise ValueError(f"Method {self.request_method} not found for path {self.request_path}")

        self.operation = self.swagger['paths'][self.request_path][self.request_method.lower()]
        self.request_params_spec = {}
        self.has_file_common_args = False
        self.path_params = []
        self.original_path_params = []
        self.query_params = []
        self.header_params = []
        self.form_params = []
        self.body_param = None
        self.file_param = None
        self.param_reverse_mapping = {}
        self.auth_groups = []

    def _to_snake_case(self, name):
        return filters.str_case_snake(name)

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

    def _build_schema_spec(self, schema, required=False, description='', path=''):
        spec = {
            'type': 'dict',
            'required': required,
            'description': description,
            'options': {}
        }

        if '$ref' in schema:
            ref = schema['$ref'].lstrip('#/definitions/')
            schema = self.swagger.get('definitions', {}).get(ref, {})

        if schema.get('type') == 'object' or 'properties' in schema:
            properties = schema.get('properties', {})
            required_props = schema.get('required', [])
            key_mapping = {}
            for prop_name, prop_schema in properties.items():
                prop_required = prop_name in required_props
                prop_desc = prop_schema.get('description', '')
                prop_spec = self._build_property_spec(prop_schema, prop_required, prop_desc, f"{path}.{prop_name}" if path else prop_name)
                ansible_name = self._to_snake_case(prop_name)
                key_mapping[ansible_name] = prop_name
                spec['options'][ansible_name] = prop_spec
            spec['key_mapping'] = key_mapping
        return spec

    def _build_property_spec(self, prop, required, description, path=''):
        if '$ref' in prop:
            ref = prop['$ref'].lstrip('#/definitions/')
            prop = self.swagger.get('definitions', {}).get(ref, {})

        p_type = prop.get('type', 'string')
        if p_type == 'object' or 'properties' in prop:
            return self._build_schema_spec(prop, required, description, path)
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
            if '$ref' in items or item_type == 'object' or 'properties' in items:
                items_schema = items if item_type == 'object' or 'properties' in items else self.swagger.get('definitions', {}).get(items['$ref'].lstrip('#/definitions/'), {})
                items_spec = self._build_schema_spec(items_schema, False, '', path)
                sub_spec['elements'] = 'dict'
                sub_spec['options'] = items_spec['options']
                sub_spec['element_key_mapping'] = items_spec['key_mapping']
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

    def _clean_spec(self, obj):
        if isinstance(obj, dict):
            new_obj = obj.copy()
            new_obj.pop('key_mapping', None)
            new_obj.pop('element_key_mapping', None)
            if 'options' in new_obj:
                new_obj['options'] = self._clean_spec(new_obj['options'])
            return new_obj
        elif isinstance(obj, list):
            return [self._clean_spec(item) for item in obj]
        else:
            return obj

    def _remap_body(self, data, spec):
        if not isinstance(data, dict):
            return data
        mapping = spec.get('key_mapping', {})
        new_data = {}
        for k, v in data.items():
            orig_k = mapping.get(k, k)
            sub_spec = spec.get('options', {}).get(k, {})
            if isinstance(v, dict) and sub_spec.get('type') == 'dict':
                new_v = self._remap_body(v, sub_spec)
            elif isinstance(v, list) and sub_spec.get('type') == 'list' and 'element_key_mapping' in sub_spec:
                element_spec = {
                    'type': 'dict',
                    'options': sub_spec.get('options', {}),
                    'key_mapping': sub_spec.get('element_key_mapping', {})
                }
                new_v = [self._remap_body(item, element_spec) for item in v]
            else:
                new_v = v
            new_data[orig_k] = new_v
        return new_data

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

    def build_argument_spec(self):
        parameters = self.operation.get('parameters', [])
        for param in parameters:
            if '$ref' in param:
                ref = param['$ref'].lstrip('#/parameters/')
                param = self.swagger.get('parameters', {}).get(ref, {})
            name_original = param.get('name')
            name = self._to_snake_case(name_original)
            self.param_reverse_mapping[name] = name_original
            in_ = param.get('in')
            required = param.get('required', False)
            description = param.get('description', '')
            if 'schema' in param and in_ == 'body':
                self.body_param = name
                self.request_params_spec[name] = self._build_schema_spec(param['schema'], required, description)
            else:
                p_type = param.get('type', 'string')
                if in_ == 'formData' and p_type == 'file':
                    self.has_file_common_args = True
                    self.file_param = name
                ansible_type = self._get_ansible_type(p_type)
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
                self.request_params_spec[name] = spec

            if in_ == 'path':
                self.path_params.append(name)
                self.original_path_params.append(name_original)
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
                    key_name_original = scheme['name']
                    key_name = self._to_snake_case(key_name_original)
                    self.param_reverse_mapping[key_name] = key_name_original
                    self.request_params_spec[key_name] = {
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
                    self.request_params_spec['username'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'description': 'Username for basic authentication'
                    }
                    self.request_params_spec['password'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'Password for basic authentication'
                    }
                    self.param_reverse_mapping['username'] = 'username'
                    self.param_reverse_mapping['password'] = 'password'
                    group.extend(['username', 'password'])
                elif scheme['type'] == 'oauth2':
                    key_name = 'access_token'
                    self.request_params_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                        'description': 'OAuth access token for authentication'
                    }
                    self.param_reverse_mapping[key_name] = 'access_token'
                    group.append(key_name)
                    self.header_params.append('Authorization')
                if group:
                    self.auth_groups.append(group)

        # Prepare required_one_of with prefixes
        prefixed_groups = [['request_params.' + g for g in group] for group in self.auth_groups]

        # Clean the request_params_spec
        cleaned_request_params = {}
        for k, v in self.request_params_spec.items():
            cleaned_request_params[k] = self._clean_spec(v)

        return {
            'argument_spec': {
                'request_params': cleaned_request_params
            },
            'mutually_exclusive': [],
            'required_together': [],
            'required_one_of': prefixed_groups if len(prefixed_groups) > 1 else [],
            'add_file_common_args': self.has_file_common_args,
            'required_if': [],
            'required_by': {},
        }

    def make_result(self, module):
        from ansible.module_utils.urls import fetch_url

        params = module.params.get('request_params', {})

        # Build path with path params
        path = self.request_path
        for i, orig in enumerate(self.original_path_params):
            val = params.get(self.path_params[i])
            if val is None:
                module.fail_json(msg=f"Required path parameter {self.path_params[i]} is missing")
            path = path.replace(f'{{{orig}}}', str(val))

        url = self.api_base_url.rstrip('/') + path

        # Query params
        query_dict = {}
        for q in self.query_params:
            val = params.get(q)
            if val is not None:
                orig_q = self.param_reverse_mapping[q]
                query_dict[orig_q] = val
        if query_dict:
            url += '?' + urlencode(query_dict)

        # Headers
        headers = {}
        for h in self.header_params:
            val = params.get(h)
            if val is not None:
                orig_h = self.param_reverse_mapping[h]
                headers[orig_h] = val

        # Auth handling
        username = params.get('username')
        password = params.get('password')
        if username and password:
            auth_str = f"{username}:{password}"
            headers['Authorization'] = 'Basic ' + base64.b64encode(auth_str.encode()).decode()

        access_token = params.get('access_token')
        if access_token:
            headers['Authorization'] = f"Bearer {access_token}"

        # Body or form data
        data = None
        if self.request_method in ['POST', 'PUT', 'PATCH']:
            if self.form_params:
                form_fields = {}
                form_files = {}
                for f in self.form_params:
                    val = params.get(f)
                    if val is not None:
                        orig_f = self.param_reverse_mapping[f]
                        if f == self.file_param:
                            src = module.params.get('src')
                            if not src:
                                module.fail_json(msg="src is required for file upload")
                            form_files[orig_f] = src
                        else:
                            form_fields[orig_f] = val
                if form_fields or form_files:
                    data, ct = self._build_multipart_data(form_fields, form_files)
                    headers['Content-Type'] = ct
            elif self.body_param and self.body_param in params:
                body_data = params[self.body_param]
                body_spec = self.request_params_spec[self.body_param]
                remapped_body = self._remap_body(body_data, body_spec)
                data = module.jsonify(remapped_body)
                if data:
                    headers['Content-Type'] = 'application/json'

        # Execute request
        resp, info = fetch_url(
            module,
            url,
            data=data,
            headers=headers,
            method=self.request_method
        )

        status = int(info.get('status', -1))

        if status == -1:
            module.fail_json(msg="Connection failed", **info)

        content = resp.read() if resp else b''

        if not (200 <= status < 300):
            try:
                err_content = json.loads(content.decode('utf-8'))
            except:
                err_content = content.decode('utf-8', errors='ignore')
            module.fail_json(
                msg=f"HTTP Error {status}",
                status=status,
                response=err_content
            )

        # Parse response
        content_type = info.get('content-type', '')
        if 'application/json' in content_type:
            try:
                result = json.loads(content.decode('utf-8'))
            except json.JSONDecodeError:
                result = content.decode('utf-8')
        else:
            result = content.decode('utf-8')

        changed = self.request_method not in ['GET', 'HEAD', 'OPTIONS']

        return {
            'changed': changed,
            'result': result
        }