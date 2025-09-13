import json, os, tempfile, base64, random, string
from urllib.parse import urlencode
from ansible.module_utils.basic import env_fallback
from ansible.module_utils.urls import open_url, fetch_url
from ansible_collections.aybarsm.all.plugins.module_utils import filters, validate

def ansible_module_swagger_argument_spec():
    return {
        'url_base': {'type': 'str', 'required': True, '_meta': {'env': True}},
        'docs_url': {'type': 'str', 'required': False, '_meta': {'env': True}},
        'docs_content': {'type': 'dict', 'required': False, '_meta': {'env': True}},
        'docs_file': {'type': 'path', 'required': False, '_meta': {'env': True}},
        'docs_cache_expires': {'type': 'int', 'required': False, 'default': 0, '_meta': {'env': True}},
        'request_method': {'type': 'str', 'required': True, 'choices': ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']},
        'request_path': {'type': 'str', 'required': True},
        'path': {'type': 'dict', 'required': False},
        'query': {'type': 'dict', 'required': False},
        'header': {'type': 'dict', 'required': False},
        'body': {'type': 'dict', 'required': False},
        'form': {'type': 'dict', 'required': False},
    }

class AnsibleModuleSwagger:
    def __init__(self,config):
        self.config = filters.combine({
            'default_arguments': {},
            'env_fallbacks': {},
            'cache_file': os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json"),
        }, config, recursive = True)

        self.module = None
        self.cache = {}
    
    def get_initial_module_arguments(self):
        module_args = self.config['default_arguments'].copy()
        if 'argument_spec' not in module_args:
            module_args['argument_spec'] = {}

        for arg, defaults in ansible_module_swagger_argument_spec().items():
            module_args['argument_spec'][arg] = defaults
            
            if defaults.get('_meta', {}).get('env', False) and arg in self.config['env_fallbacks']:
                module_args['argument_spec'][arg]['fallback'] = (env_fallback, [self.config['env_fallbacks'][arg]])
            
            if '_meta' in module_args['argument_spec'][arg]:
                del module_args['argument_spec'][arg]['_meta']
        
        if 'mutually_exclusive' not in module_args:
            module_args['mutually_exclusive'] = []
        
        module_args['mutually_exclusive'].extend([
            ['docs_url', 'docs_content', 'docs_file']
        ])
        
        if 'required_one_of' not in module_args:
            module_args['required_one_of'] = []
        
        module_args['required_one_of'].extend([
            ['docs_url', 'docs_content', 'docs_file']
        ])
        
        if 'required_if' not in module_args:
            module_args['required_if'] = []
        
        module_args['required_if'].extend([
            ['request_method', 'POST', ['body']],
            ['request_method', 'PUT', ['body']],
            ['request_method', 'PATCH', ['body']],
        ])

        return module_args

class AnsibleModuleSwaggerResolver:
    def __init__(self, swagger, request_method, request_path, descriptions = True):
        self.swagger = swagger
        self.method = request_method.upper()
        self.path = request_path
        self.descriptions = descriptions

        if self.path not in self.swagger.get('paths', {}):
            raise ValueError(f"Path {self.path} not found in Swagger docs")

        if self.method.lower() not in self.swagger['paths'][self.path]:
            raise ValueError(f"Method {self.method} not found for path {self.path}")

        self.operation = self.swagger['paths'][self.path][self.method.lower()]
        
        self.argument_spec = {}
        self.has_file_common_args = False
        self.params = {
            'path': [],
            'query': [],
            'header': [],
            'body': [],
            'form': [],
        }
        self.body_param = None
        self.auth_groups = []

    def _build_schema_spec(self, schema, required=False, description=''):
        spec = {
            'type': 'dict',
            'required': required,
            'options': {}
        }
        
        if self.descriptions and validate.filled(description):
            spec['description'] = description

        if '$ref' in schema:
            ref = schema['$ref'].lstrip('#/definitions/')
            schema = self.swagger.get('definitions', {}).get(ref, {})

        if schema.get('type') == 'object' or 'properties' in schema:
            properties = schema.get('properties', {})
            required_props = schema.get('required', [])
            for prop_name, prop in properties.items():
                prop_required = prop_name in required_props
                prop_desc = prop.get('description', '')
                prop_spec = self._build_property_spec(prop, prop_required, prop_desc)
                spec['options'][prop_name] = prop_spec
        return spec

    def _build_property_spec(self, prop, required, description = ''):
        p_type = prop.get('type', 'string')
        if p_type == 'object' or 'properties' in prop:
            return self._build_schema_spec(prop, required, description)
        elif p_type == 'array':
            items = prop.get('items', {})
            item_type = items.get('type', 'string')
            elements = filters.to_ansible_type(item_type)
            sub_spec = {
                'type': 'list',
                'required': required,
                'elements': elements
            }
            
            if self.descriptions and validate.filled(description):
                sub_spec['description'] = description
            
            if '$ref' in items or items.get('type') == 'object' or 'properties' in items:
                sub_spec['elements'] = 'dict'
                sub_spec['options'] = self._build_schema_spec(items, False, '').get('options', {})
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
        else:
            sub_spec = {
                'type': filters.to_ansible_type(p_type),
                'required': required,
            }
            if self.descriptions and validate.filled(description):
                sub_spec['description'] = description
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
                self.params['body'].append(name)
            else:
                p_type = param.get('type', 'string')
                ansible_type = filters.to_ansible_type(p_type)
                if p_type == 'file':
                    self.has_file_common_args = True
                spec = {
                    'type': ansible_type,
                    'required': required,
                }
                if self.descriptions and validate.filled(description):
                    spec['description'] = description
                
                if 'default' in param:
                    spec['default'] = param['default']
                if 'enum' in param:
                    spec['choices'] = param['enum']
                if p_type == 'array':
                    items = param.get('items', {})
                    spec['elements'] = filters.to_ansible_type(items.get('type', 'string'))
                self.argument_spec[name] = spec
            
            if in_ == 'path':
                self.params['path'].append(name)
            elif in_ == 'query':
                self.params['query'].append(name)
            elif in_ == 'header':
                self.params['header'].append(name)
            elif in_ == 'formData':
                self.params['form'].append(name)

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
                    }
                    
                    if self.descriptions:
                        self.argument_spec[key_name]['description'] = 'API key for authentication'
                        
                    group.append(key_name)
                    if scheme['in'] == 'header':
                        self.params['header'].append(key_name)
                    elif scheme['in'] == 'query':
                        self.params['query'].append(key_name)
                elif scheme['type'] == 'basic':
                    self.argument_spec['username'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                    }
                        
                    self.argument_spec['password'] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                    }
                    
                    if self.descriptions:
                        self.argument_spec['username']['description'] = 'Username for basic authentication'
                        self.argument_spec['password']['description'] = 'Password for basic authentication'
                        
                    group.extend(['username', 'password'])
                elif scheme['type'] == 'oauth2':
                    key_name = 'access_token'
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': not multiple_auth if auth_required else False,
                        'no_log': True,
                    }
                    
                    if self.descriptions:
                        self.argument_spec[key_name]['description'] = 'OAuth access token for authentication'
                    
                    group.append(key_name)
                    self.params['header'].append('Authorization')
                if group:
                    self.auth_groups.append(group)
        
        argument_spec = {}
        
        for param in self.params['path']:
            if 'path' not in argument_spec:
                argument_spec['path'] = {'type': 'dict', 'required': False, 'options': {}}
            
            if self.argument_spec[param].get('required', False) and not argument_spec['path']['required']:
                argument_spec['path']['required'] = True
            
            argument_spec['path']['options'][param] = self.argument_spec[param]
        
        for param in self.params['query']:
            if 'query' not in argument_spec:
                argument_spec['query'] = {'type': 'dict', 'required': False, 'options': {}}
            
            if self.argument_spec[param].get('required', False) and not argument_spec['query']['required']:
                argument_spec['query']['required'] = True
            
            argument_spec['query']['options'][param] = self.argument_spec[param]
        
        for param in self.params['header']:
            if 'header' not in argument_spec:
                argument_spec['header'] = {'type': 'dict', 'required': False, 'options': {}}
                
            if self.argument_spec[param].get('required', False) and not argument_spec['header']['required']:
                argument_spec['header']['required'] = True

            argument_spec['header']['options'][param] = self.argument_spec[param]
        
        for param in self.params['body']:
            if 'body' not in argument_spec:
                argument_spec['body'] = {'type': 'dict', 'required': False, 'options': {}}
            
            if self.argument_spec[param].get('required', False) and not argument_spec['body']['required']:
                argument_spec['body']['required'] = True
            
            argument_spec['body']['options'][param] = self.argument_spec[param]
        
        for param in self.params['body']:
            if 'data' not in argument_spec:
                argument_spec['data'] = {'type': 'dict', 'required': False, 'options': {}}
            
            if self.argument_spec[param].get('required', False) and not argument_spec['data']['required']:
                argument_spec['data']['required'] = True
            
            argument_spec['data']['options'][param] = self.argument_spec[param]
        
        return {
            'argument_spec': argument_spec,
            'mutually_exclusive': [],
            'required_together': [],
            # 'required_one_of': self.auth_groups if len(self.auth_groups) > 1 else [],
            'required_one_of': [],
            'add_file_common_args': self.has_file_common_args,
            'required_if': [],
            'required_by': {},
        }