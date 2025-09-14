import json, os, tempfile, base64, random, string
from datetime import datetime, timezone
from urllib.parse import urlencode
from ansible.module_utils.urls import open_url, fetch_url
from ansible_collections.aybarsm.all.plugins.module_utils.tools import Validate, Filter

def ansible_module_swagger_argument_spec():
    return {
        'url_base': {'type': 'str', 'required': True, '_meta': {'env': True}},
        'docs_url': {'type': 'str', 'required': False, '_meta': {'env': True}},
        'docs_validate_certs': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
        'docs_content': {'type': 'json', 'required': False, '_meta': {'env': True}},
        'docs_file': {'type': 'path', 'required': False, '_meta': {'env': True}},
        'docs_cache_expires': {'type': 'int', 'required': False, 'default': 0, '_meta': {'env': True}},
        'request_method': {'type': 'str', 'required': True, 'choices': ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']},
        'request_path': {'type': 'str', 'required': True},
        'path': {'type': 'dict', 'required': False, 'default': {}},
        'query': {'type': 'dict', 'required': False, 'default': {}},
        'header': {'type': 'dict', 'required': False, 'default': {}},
        'body': {'type': 'dict', 'required': False, 'default': {}},
        'form': {'type': 'dict', 'required': False, 'default': {}},

        'validate_certs': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
        'use_proxy': {'type': 'bool', 'required': False, 'default': False, '_meta': {'env': True}},
        'url_username': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'url_password': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'http_agent': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'force_basic_auth': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'client_cert': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'client_key': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'use_gssapi': {'type': 'bool', 'required': False, 'default': False, '_meta': {'env': True}},
    }

def ansible_module_swagger_mutually_exclusive():
    return [
        ['docs_url', 'docs_content', 'docs_file'],
        ['docs_content', 'docs_file', 'docs_validate_certs'],
    ]

def ansible_module_swagger_required_one_of():
    return [
        ['docs_url', 'docs_content', 'docs_file'],
    ]

class AnsibleModuleSwagger:
    def __init__(self, config = {}):
        self.config = Filter.combine({
            'default_arguments': {},
            'default_values': {},
            'env_fallbacks': {},
            'cache_file': os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json"),
        }, config, recursive = True)

        self.values = self.config['default_values'].copy()
        self.method = ''
        self.path = ''
        self.swagger = {}
        self.descriptions = True
        self.operation = {}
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

    def get_initial_module_arguments(self):
        from ansible.module_utils.basic import env_fallback
        module_args = self.config['default_arguments'].copy()
        argument_spec = ansible_module_swagger_argument_spec()
        mutually_exclusive = ansible_module_swagger_mutually_exclusive()
        required_one_of = ansible_module_swagger_required_one_of()

        if Validate.contains(self.values, *['docs_url', 'docs_content', 'docs_file']):
            del argument_spec['docs_url']
            del argument_spec['docs_content']
            del argument_spec['docs_file']
            del argument_spec['docs_validate_certs']
            mutually_exclusive = []
            required_one_of = []

        if 'argument_spec' not in module_args:
            module_args['argument_spec'] = {}

        for arg, defaults in argument_spec.items():
            module_args['argument_spec'][arg] = defaults
            
            if defaults.get('_meta', {}).get('env', False) and arg in self.config['env_fallbacks']:
                module_args['argument_spec'][arg]['fallback'] = (env_fallback, [self.config['env_fallbacks'][arg]])
            
            if '_meta' in module_args['argument_spec'][arg]:
                del module_args['argument_spec'][arg]['_meta']
        
        if Validate.filled(required_one_of):
            if 'required_one_of' not in module_args:
                module_args['required_one_of'] = []
            
            module_args['required_one_of'].extend(required_one_of)
        
        if Validate.filled(mutually_exclusive):
            if 'mutually_exclusive' not in module_args:
                module_args['mutually_exclusive'] = []
            
            module_args['mutually_exclusive'].extend(mutually_exclusive)

        return module_args

    def _get_cache(self):
        if os.path.exists(self.config['cache_file']):
            with open(self.config['cache_file']) as f:
                return json.load(f)
        
        return {'meta': {}, 'docs': {}}

    def _save_cache(self, cache):        
        with open(self.config['cache_file'], "w") as f:
            json.dump(cache, f)

    def get_final_module_arguments(self, initial_args, values):
        ts = int(datetime.now(timezone.utc).timestamp())
        self.values = Filter.combine(self.values, values, recursive = True)
        self.method = self.values.get('request_method', '')
        self.path = self.values.get('request_path', '')
        self.swagger = {}
        self.resolver = None
        cache = self._get_cache()
        expires = int(self.values.get('docs_cache_expires', 0))

        cfg = {
            'url': {
                'base': self.values.get('url_base'),
                'base_stripped': Filter.str_after(Filter.str_after(self.values.get('url_base'), 'https://'), 'http://')
            },
            'hash': {},
        }

        for type in ['url', 'file', 'content']:
            cfg['value'] = self.values.get('docs_' + type, '')
            
            if Validate.filled(cfg['value']):
                cfg['type'] = type
                cfg['hash']['docs'] = Filter.to_md5('|'.join([type, cfg['value']]))
                break
        
        cfg['hash'] = Filter.to_md5('|'.join([type, cfg['value'], cfg['url']['base_stripped']]))

        docs_hash = cache['meta'].get(cfg['hash'])
        if docs_hash and (expires == 0 or  ts <= (cache['docs'][docs_hash]['ts'] + expires)):
            self.swagger = json.loads(cache['docs'][docs_hash]['val'])

        if not self.swagger:
            if cfg['type'] == 'content':
                self.swagger = json.loads(cfg['value'])
            elif cfg['type'] == 'file':
                self.swagger = json.loads((lambda f: f.read())(open(cfg['value'])))
            else:
                self.swagger = json.loads(open_url(url = cfg['value'], validate_certs = self.values.get('docs_verify_ssl', True)).read().decode('utf-8'))
            
            docs_hash = Filter.to_md5(json.dumps(self.swagger))
            cache['docs'][docs_hash] = {'ts': ts, 'val': self.swagger}
            cache['meta'][cfg['hash']] = docs_hash
            self._save_cache(cache)
        
        if self.path not in self.swagger.get('paths', {}):
            raise ValueError(f"Path {self.path} not found in Swagger docs")

        if self.method.lower() not in self.swagger['paths'][self.path]:
            raise ValueError(f"Method {self.method} not found for path {self.path}")
        
        self.operation = self.swagger['paths'][self.path][self.method.lower()]
        self.descriptions = False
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

        for arg in initial_args['argument_spec'].keys():
            if 'fallback' in initial_args['argument_spec'][arg]:
                del initial_args['argument_spec'][arg]['fallback']

            if arg in self.params.keys() and 'default' in initial_args['argument_spec'][arg]:
                del initial_args['argument_spec'][arg]['default']
        
        return Filter.combine(initial_args, self._build_argument_spec(), recursive = True, list_merge = 'append_rp')

    def _build_schema_spec(self, schema, required=False, description=''):
        spec = {
            'type': 'dict',
            'required': required,
            'options': {}
        }
        
        if self.descriptions and Validate.filled(description):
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
            elements = Filter.to_ansible_type(item_type)
            sub_spec = {
                'type': 'list',
                'required': required,
                'elements': elements
            }
            
            if self.descriptions and Validate.filled(description):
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
                'type': Filter.to_ansible_type(p_type),
                'required': required,
            }
            if self.descriptions and Validate.filled(description):
                sub_spec['description'] = description
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
    
    def _build_argument_spec(self):
        parameters = self.operation.get('parameters', [])
        required_together = []
        required_one_of = []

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
                ansible_type = Filter.to_ansible_type(p_type)
                if p_type == 'file':
                    self.has_file_common_args = True
                spec = {
                    'type': ansible_type,
                    'required': required,
                }
                if self.descriptions and Validate.filled(description):
                    spec['description'] = description
                
                if 'default' in param:
                    spec['default'] = param['default']
                if 'enum' in param:
                    spec['choices'] = param['enum']
                if p_type == 'array':
                    items = param.get('items', {})
                    spec['elements'] = Filter.to_ansible_type(items.get('type', 'string'))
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
        is_required = not multiple_auth if auth_required else False
        sec_mutually_exclusive = []

        for sec in security:
            for scheme_name in sec:
                if scheme_name not in security_defs:
                    continue
                scheme = security_defs[scheme_name]
                sec_in = scheme.get('in', '')
                sec_type = scheme.get('type')
                if sec_type in ['apiKey', 'oauth2']:
                    is_oauth = sec_type == 'oauth2'
                    sec_in = 'header' if is_oauth else sec_in
                    key_name = scheme['name']
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': is_required,
                        'no_log': True,
                    }
                    
                    if self.descriptions:
                        self.argument_spec[key_name]['description'] = 'API key for authentication'
                    
                    self.params[sec_in].append(key_name)
                    
                elif scheme['type'] == 'basic':
                    self.argument_spec['url_username'] = {
                        'type': 'str',
                        'required': is_required,
                    }
                        
                    self.argument_spec['url_password'] = {
                        'type': 'str',
                        'required': is_required,
                        'no_log': True,
                    }
                    
                    if self.descriptions:
                        self.argument_spec['url_username']['description'] = 'Username for basic authentication'
                        self.argument_spec['url_password']['description'] = 'Password for basic authentication'
                        
                    group.extend(['url_username', 'url_password'])
                    required_together.append(['url_username', 'url_password'])
                elif scheme['type'] == 'oauth2':
                    key_name = 'access_token'
                    self.argument_spec[key_name] = {
                        'type': 'str',
                        'required': is_required,
                        'no_log': True,
                    }
                    
                    if self.descriptions:
                        self.argument_spec[key_name]['description'] = 'OAuth access token for authentication'
                    
                    group.append(key_name)
                    self.params['header'].append('Authorization')
        
        argument_spec = {}

        for section, params in self.params.items():
            argument_spec[section] = {'type': 'dict', 'required': False, 'options': {}, 'default': {}}
            for param in params:
                argument_spec[section]['options'][param] = self.argument_spec[param]

                if self.argument_spec[param].get('required', False) and not argument_spec[section]['required']:
                    argument_spec[section]['required'] = True
                    if 'default' in argument_spec[section]:
                        del argument_spec[section]['default']
        
        return {
            'argument_spec': argument_spec,
            'mutually_exclusive': [],
            'required_together': required_together,
            # 'required_one_of': self.auth_groups if len(self.auth_groups) > 1 else [],
            'required_one_of': [],
            'add_file_common_args': self.has_file_common_args,
            'required_if': [],
            'required_by': {},
        }
    
    def make_result(self, values, module):
        self.values = Filter.combine(self.values, values, module.params, recursive = True)
        module.params = self.values.copy()

        for arg, val in self.values['path'].items():
            path = self.path.replace(f'{{{arg}}}', str(val))

        url = self.values['url_base'].rstrip('/') + path
        
        if 'header' not in self.values:
            self.values['header'] = {}
        
        for header, target in {'Content-Type': 'consumes', 'Accept': 'produces'}.items():
            self.values['header'][header] = self.values['header'].get(header, '')
            if Validate.blank(self.values['header'][header]):

                if 'application/json' in self.swagger.get(target, []):
                    self.values['header']['Content-Type'] = 'application/json'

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
        resp = fetch_url(
            module = module,
            url = url,
            method = self.method.upper()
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

    