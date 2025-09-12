import json
import os
import random
import string
import base64

from urllib.request import urlopen
from urllib.parse import urlencode

class AnsibleModuleSwagger:
    def __init__(self, api_docs_url, api_base_url, request_method, request_path):
        self.api_docs_url = api_docs_url
        self.api_base_url = api_base_url
        self.request_method = request_method.upper()
        self.request_path = request_path

        try:
            response = urlopen(self.api_docs_url)
            self.swagger = json.loads(response.read().decode('utf-8'))
        except Exception as e:
            raise RuntimeError(f"Failed to fetch Swagger docs: {str(e)}")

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

        self._build_argument_spec()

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

    def make_final_module_arguments(self):
        return {
            'argument_spec': self.argument_spec,
            'mutually_exclusive': [],
            'required_together': [],
            'required_one_of': self.auth_groups if len(self.auth_groups) > 1 else [],
            'add_file_common_args': self.has_file_common_args,
            'required_if': [],
            'required_by': {},
        }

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

    def make_result(self):
        from ansible.module_utils.basic import AnsibleModule
        from ansible.module_utils.urls import fetch_url

        module = AnsibleModule(**self.make_final_module_arguments())

        params = module.params

        # Build URL with path params
        path = self.request_path
        for p in self.path_params:
            if params.get(p) is not None:
                path = path.replace('{' + p + '}', str(params[p]))

        url = self.api_base_url.rstrip('/') + path

        # Query params
        query_dict = {q: params[q] for q in self.query_params if params.get(q) is not None}
        if query_dict:
            url += '?' + urlencode(query_dict, doseq=True)

        # Headers
        headers = {h: params[h] for h in self.header_params if params.get(h) is not None}

        # Auth
        auth = None
        security_defs = self.swagger.get('securityDefinitions', {})
        security = self.operation.get('security', self.swagger.get('security', []))
        for sec in security:
            for scheme_name in sec:
                scheme = security_defs.get(scheme_name, {})
                if scheme.get('type') == 'basic':
                    if params.get('username') and params.get('password'):
                        auth = (params['username'], params['password'])
                elif scheme.get('type') == 'oauth2':
                    if params.get('access_token'):
                        headers['Authorization'] = f"Bearer {params['access_token']}"

        if auth:
            auth_str = f"{auth[0]}:{auth[1]}"
            headers['Authorization'] = 'Basic ' + base64.b64encode(auth_str.encode('utf-8')).decode('ascii')

        # Body or form data
        data = None
        if self.request_method in ['POST', 'PUT', 'PATCH']:
            if self.form_params:
                form_fields = {f: params[f] for f in self.form_params if self.argument_spec[f]['type'] != 'path' and params.get(f) is not None}
                form_files = {f: params[f] for f in self.form_params if self.argument_spec[f]['type'] == 'path' and params.get(f) is not None}
                if form_fields or form_files:
                    data, ct = self._build_multipart_data(form_fields, form_files)
                    headers['Content-Type'] = ct
            elif self.body_param:
                body = params.get(self.body_param)
                if body:
                    data = module.jsonify(body)
                    headers['Content-Type'] = 'application/json'

        # Execute request
        resp, info = fetch_url(module, url, data=data, headers=headers, method=self.request_method)

        status = info['status']
        if status == -1:
            module.fail_json(msg="Request failed", **info)

        content = resp.read() if resp else b''

        # Parse response
        if 'application/json' in info.get('content_type', ''):
            try:
                result = json.loads(content.decode('utf-8'))
            except json.JSONDecodeError:
                result = content.decode('utf-8')
        else:
            result = content.decode('utf-8')

        # Check success
        responses = self.operation.get('responses', {})
        if not (200 <= status < 300):
            module.fail_json(msg=f"HTTP Error {status}", response=result, url=url)

        changed = self.request_method not in ['GET', 'HEAD']

        return {
            'changed': changed,
            'status': status,
            'result': result
        }