import json, os, tempfile, base64, random, string
from datetime import datetime, timezone
from urllib.parse import urlencode
from ansible.module_utils.urls import open_url, fetch_url
from ansible.module_utils.basic import env_fallback
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible.module_utils.basic import _load_params
import pydash as dot

def swagger_arguments_meta():
    return {
        'argument_spec': {
            'url_base': {'env': True},
            'docs_url': {'env': True},
            'docs_validate_certs': {'env': True},
            'docs_content': {'env': True},
            'docs_file': {'env': True},
            'docs_cache_expires': {'env': True},
            'api_key': {'env': True},
            'validate_certs': {'env': True},
            'use_proxy': {'env': True},
            'url_username': {'env': True},
            'url_password': {'env': True},
            'http_agent': {'env': True},
            'force_basic_auth': {'env': True},
            'client_cert': {'env': True},
            'client_key': {'env': True},
            'ca_path': {'env': True},
            'use_gssapi': {'env': True},
            'force': {'env': True},
            'timeout': {'env': True},
            'unix_socket': {'env': True},
            'unredirected_headers': {'env': True},
            'use_netrc': {'env': True},
            'decompress': {'env': True},
            'ciphers': {'env': True},
        },
    }

def swagger_arguments():
    return {
        'argument_spec': {
            'url_base': {'type': 'str', 'required': True},
            'docs_url': {'type': 'str', 'required': False},
            'docs_validate_certs': {'type': 'bool', 'required': False, 'default': True},
            'docs_content': {'type': 'json', 'required': False},
            'docs_file': {'type': 'path', 'required': False},
            'docs_cache_expires': {'type': 'int', 'required': False, 'default': 0},
            'request_method': {'type': 'str', 'required': True, 'choices': ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']},
            'request_path': {'type': 'str', 'required': True},
            'api_key': {'type': 'str', 'required': False},
            'path': {'type': 'dict', 'required': False},
            'query': {'type': 'dict', 'required': False},
            'header': {'type': 'dict', 'required': False},
            'body': {'type': 'dict', 'required': False},
            'form': {'type': 'dict', 'required': False},
            'validate_certs': {'type': 'bool', 'required': False, 'default': True},
            'use_proxy': {'type': 'bool', 'required': False, 'default': False},
            'url_username': {'type': 'str', 'required': False, 'default': ''},
            'url_password': {'type': 'str', 'required': False, 'default': '', 'no_log': True},
            'http_agent': {'type': 'str', 'required': False, 'default': ''},
            'force_basic_auth': {'type': 'str', 'required': False, 'default': ''},
            'client_cert': {'type': 'str', 'required': False, 'default': None},
            'client_key': {'type': 'str', 'required': False, 'default': None},
            'ca_path': {'type': 'str', 'required': False, 'default': None},
            'use_gssapi': {'type': 'bool', 'required': False, 'default': False},
            'force': {'type': 'bool', 'required': False, 'default': False},
            'timeout': {'type': 'int', 'required': False, 'default': 10},
            'unix_socket': {'type': 'str', 'required': False, 'default': None},
            'unredirected_headers': {'type': 'list', 'required': False, 'default': None, 'elements': 'str'},
            'use_netrc': {'type': 'bool', 'required': False, 'default': True},
            'decompress': {'type': 'bool', 'required': False, 'default': True},
            'ciphers': {'type': 'list', 'required': False, 'default': None, 'elements': 'str'},
        },
        'mutually_exclusive': [
            ['docs_url', 'docs_content', 'docs_file'],
            ['docs_content', 'docs_file', 'docs_validate_certs'],
        ],
        'required_one_of': [
            ['docs_url', 'docs_content', 'docs_file'],
        ],
        'required_together': [],
        'required_if': [],
        'required_by': {},
        'add_file_common_args': False,
        'supports_check_mode': False,
    }

class SwaggerOld:
    def __init__(self, config = {}):
        config = Data.combine({
            'default_arguments': {},
            'default_params': {
                'path': {},
                'query': {},
                'header': {},
                'body': {},
                'form': {},
            },
            'env_fallbacks': {},
            'cache_file': os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json"),
            'descriptions': False,
            'mapping': {},
            'ignore': [],
        }, config, recursive = True, list_merge = 'append_rp')
        
        self._meta = swagger_arguments_meta()
        self._default = {
            'arguments': config['default_arguments'],
            'params': config['default_params'],
        }
        self._params = Data.combine(dict(_load_params()), config['default_params'], recursive = True, list_merge = 'prepend_rp')
        self._arguments = Data.combine(swagger_arguments(), config['default_arguments'], recursive = True, list_merge = 'prepend_rp')
        self._descriptions = config['descriptions']
        self._env_fallbacks = config['env_fallbacks']
        self._cache_file = config['cache_file']
        self._cache = self._retrieve_cache()
        self._mapping = config['mapping']
        self._ignore = config['ignore']
        self._ts = int(datetime.now(timezone.utc).timestamp())
        self._expires = self.params('docs_cache_expires', 0)
        self._swagger = {}
        self._initalise()

    def _initalise(self):
        for arg in self.argument_spec().keys():
            if self.meta(f'argument_spec.{arg}.env', False) and arg in self._env_fallbacks:
                dot.set_(self._arguments, f'argument_spec.{arg}.fallback', (env_fallback, [self._env_fallbacks[arg]]))
        
        self._set_operation()

    def _set_operation(self):
        has_path = Validate.filled(self.path())
        has_method = self.method() in self.argument_spec('request_method.choices')
        has_url = Validate.filled(self.url_base())
        docs_param = ''
        
        for type in ['url', 'file', 'content']:
            if Validate.filled(self.params(f'docs_{type}')):
                docs_param = f'docs_{type}'
        
        if not all([has_path, has_method, has_url, Validate.filled(docs_param)]):
            return

        docs_value = self.params(docs_param, '')
        hash_main = Str.to_md5('|'.join([docs_param, docs_value, self.url_base()]))
        hash_docs = self.cache(f'meta.{hash_main}')

        if hash_docs and (self._expires == 0 or self._ts <= (self.cache(f'docs.{hash_docs}.ts') + self._expires)):
            self._swagger = self.cache(f'docs.{hash_docs}.val')

        if not self._swagger:
            if docs_param == 'docs_content':
                self._swagger = json.loads(docs_value)
            elif docs_param == 'docs_file':
                self._swagger = json.loads((lambda f: f.read())(open(docs_value)))
            else:
                self._swagger = json.loads(open_url(url = docs_value, validate_certs = self.params('docs_verify_ssl', True)).read().decode('utf-8'))
            
            hash_docs = Str.to_md5(json.dumps(self.swagger()))
            dot.set_(self._cache, f'docs.{hash_docs}', {'ts': self._ts, 'val': self._swagger})
            dot.set_(self._cache, f'meta.{hash_main}', hash_docs)
            self._save_cache(self._cache)
        
        if self.path() not in self.swagger('paths', {}):
            raise ValueError(f"Path {self.path()} not found in Swagger docs")

        if self.method().lower() not in self.swagger(f'paths.{self.path()}'):
            raise ValueError(f"Method {self.method()} not found for path {self.path()}")
        
        self._build_argument_spec()
        self._finalise_argument_spec()
    
    def _finalise_argument_spec(self):
        arg_specs = self.argument_spec().copy()

        # for arg, entry in self.argument_spec().items():
        #     if arg in ['path', 'query', 'header', 'body', 'form']:
        #         if Validate.blank(dot.get(entry, 'options', {})):
        #             dot.unset(arg_specs, arg)
        #             continue
            
        #     if dot.get(entry, 'type') == 'dict':
        #         for key in dot.get(entry, 'options', {}).keys():
        #             if dot.has(self._default, f'params.{arg}.{key}'):
        #                 dot.unset(arg_specs, f'{arg}.{key}')
        #     elif dot.has(self._default, f'params.{arg}'):
        #         dot.unset(arg_specs, arg)
        
        # for src, dst in self.mapping().items():
        #     dot.set_(arg_specs, dst, self.arguments(f'argument_spec.{src}'))
        #     dot.unset(arg_specs, src)
            # if Filter.str_find(src, '.') != src:
            #     trg = []
            #     key = []
            #     for segment in '.'.split(src):
            #         key.append(segment)
            #         if self.argument_spec('.'.join(key + ['type'])) == 'dict':
            #             trg.extend(key + ['options'])
            # else:
            #     dot.set_(self._arguments, f'argument_spec.{dst}', self.arguments(f'argument_spec.{src}'))
            #     dot.unset(self._arguments, f'argument_spec.{src}')

    def _build_argument_spec(self):
        for param in self.operation('parameters', []):
            if '$ref' in param:
                ref = param['$ref'].lstrip('#/parameters/')
                param = self.swagger(f'parameters.{ref}', {})
            param_name = param.get('name')
            param_in = param.get('in')
            param_type = param.get('type', 'string')

            if 'schema' in param and param_in == 'body':
                spec = self._build_schema_spec(param['schema'], param.get('required', False), param.get('description', ''))
            # TODO: Implement file handling
            elif param_type != 'file':
                spec = {
                    'type': Filter.to_ansible_type(param_type),
                    'required': param.get('required', False),
                }

                if self._descriptions and Validate.filled(param.get('description', '')):
                    spec['description'] = param.get('description', '')
                
                if 'default' in param:
                    spec['default'] = param['default']
                if 'enum' in param:
                    spec['choices'] = param['enum']
                if param_type == 'array':
                    items = param.get('items', {})
                    spec['elements'] = Filter.to_ansible_type(items.get('type', 'string'))
            else:
                continue
            
            dot.set_(self._arguments, f'argument_spec.{param_in}.options.{param_name}', spec)

            if spec['required'] and not self.argument_spec(f'{param_in}.required', False):
                self._arguments['argument_spec'][param_in]['required'] = True
                if 'default' in self.argument_spec(param_in, {}):
                    dot.unset(self._arguments, f'argument_spec.{param_in}.default')
        
        self._build_security_spec()

    def _build_schema_spec(self, schema, required, description):
        spec = {
            'type': 'dict',
            'required': required,
            'options': {}
        }
        
        if self._descriptions and Validate.filled(description):
            spec['description'] = description

        if '$ref' in schema:
            ref = schema['$ref'].lstrip('#/definitions/')
            schema = self.swagger(f'definitions.{ref}', {})

        if schema.get('type') == 'object' or 'properties' in schema:
            properties = schema.get('properties', {})
            required_props = schema.get('required', [])
            for prop_name, prop in properties.items():
                prop_required = prop_name in required_props
                prop_spec = self._build_property_spec(prop, prop_required, prop.get('description', ''))
                spec['options'][prop_name] = prop_spec
        
        return spec

    def _build_property_spec(self, prop, required, description):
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
            
            if self._descriptions and Validate.filled(description):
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
            if self._descriptions and Validate.filled(description):
                sub_spec['description'] = description
            if 'enum' in prop:
                sub_spec['choices'] = prop['enum']
            if 'default' in prop:
                sub_spec['default'] = prop['default']
            return sub_spec
    
    def _build_security_spec(self):
        sec_defs = Data.all_except(self.swagger('securityDefinitions', {}), blank=True)
        sec_op = Data.all_except(self.operation('security', self.swagger('security', [])), blank=True)
        sec_op = list({k for d in sec_op for k in d if k in sec_defs})
        required_one_of = []

        if Validate.blank(sec_op):
            return

        for sec_def_name in sec_op:
            sec_def = sec_defs.get(sec_def_name, {})
            sec_type = sec_def.get('type')
            spec = {
                'type': 'str',
                'required': len(sec_op) == 1,
                'no_log': True,
            }
            if sec_type == 'apiKey':
                sec_key = sec_def.get('name')
                sec_in = sec_def.get('in')

                if self._descriptions:
                    spec['description'] = 'API key for authentication'
                
                self._mapping[f'{sec_in}.{sec_key}'] = 'api_key'
                dot.set_(self._arguments, f'{sec_in}.{sec_key}', spec)
                
                if len(sec_op) > 1:
                    required_one_of.append('api_key')
            elif sec_type == 'basic':
                specUser = spec.copy()
                specUser['no_log'] = False
                specPwd = spec.copy()

                if self._descriptions:
                    specUser['description'] = 'Username for basic authentication'
                    specPwd['description'] = 'Password for basic authentication'

                dot.set_(self._arguments, f'argument_spec.url_username', specUser)
                dot.set_(self._arguments, f'argument_spec.url_password', specPwd)
                self._arguments['required_together'].append(['url_username', 'url_password'])
                
                if len(sec_op) > 1:
                    required_one_of.append('url_username')
            
        if Validate.filled(required_one_of):
            self._arguments['required_one_of'].append(required_one_of)
            self._arguments['mutually_exclusive'].append(required_one_of)
    
    def make_result(self, module = None):
        params = self._params.copy()
        
        if Validate.filled(self.mapping()):
            for dst, src in self.mapping().items():
                dot.set_(params, dst, self.params(src))

        path = self.path()
        for arg, val in self.params('path', {}).items():
            path = path.replace(f'{{{arg}}}', str(val))
        
        query = Data.all_except(self.params('query', {}), blank=True)
        if Validate.filled(self.argument_spec('query.options', {})) and Validate.filled(query):
            query = '?' + Str.urlencode(query)
        else:
            query = ''

        url = self.url_base().rstrip('/') + path + query
        
        for header, target in {'Content-Type': 'consumes', 'Accept': 'produces'}.items():
            if Validate.filled(dot.get(params, f'header.{header}')):
                continue

            if 'application/json' in self.swagger(target, []) or Validate.blank(self.swagger(target, [])):
                header_val = 'application/json'
            else:
                header_val = self.swagger(target, [])[0]

            dot.set_(params, f'header.{header}', header_val)

        kwargs = {
            'url': url,
            'headers': params.get('header', {}),
            'method': self.method().upper(),
            'data': params.get('body', {}) if self.should_send_data() else None,
            'use_proxy': params.get('use_proxy'),
            'force': params.get('force', False),
            'timeout': params.get('timeout', 10),
            'use_gssapi': params.get('use_gssapi', False),
            'unix_socket': params.get('unix_socket'),
            'ca_path': params.get('ca_path'),
            'unredirected_headers': params.get('unredirected_headers'),
            'decompress': params.get('decompress', True),
            'ciphers': params.get('use_proxy'),
            'use_netrc': params.get('use_netrc', True),
        }

        if not module:
            return open_url(**kwargs)
        
        kwargs = Data.merge_dicts(kwargs, {'module': module})

        # Execute request
        resp, info = fetch_url(**kwargs)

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

        changed = self.method() not in ['GET', 'HEAD', 'OPTIONS']

        return {
            'changed': changed,
            'result': result
        }
    
    # def _set_argument_spec(self, trg, val):


    def mapping(self):
        return self._mapping

    def arguments_default(self):
        return swagger_arguments()

    def should_send_data(self):
        return self.method().upper() not in ['GET', 'HEAD', 'OPTIONS']

    def meta(self, key = '', default = None):
        return self._get_value(self._meta, key, default)

    def expired(self):
        return self._expires

    def default(self, key = '', default = None):
        return self._get_value(self._default, key, default)

    def cache(self, key = '', default = None):
        return self._get_value(self._cache, key, default)
    
    def arguments(self, key = '', default = None):
        return self._get_value(self._arguments, key, default)
    
    def argument_spec(self, key = '', default = None):
        key = 'argument_spec' + (f'.{key}' if Validate.filled(key) else '')
        return self._get_value(self._arguments, key, default)
    
    def params(self, key = '', default = None):
        return self._get_value(self._params, key, default)
    
    def swagger(self, key = '', default = None):
        return self._get_value(self._swagger, key, default)

    def operation(self, key = '', default = None):
        path = f'paths.{self.path()}.{self.method().lower()}' + (f'.{key}' if Validate.filled(key) else '')
        return self._get_value(self._swagger, path, default)

    def method(self):
        return self.params('request_method', '')

    def path(self):
        return self.params('request_path', '')
    
    def url_base(self):
        return self.params('url_base', '')
    
    def url_stripped(self):
        return Str.url_strip(self.url_base())
    
    def _get_value(self, container, key = '', default = None):
        return dot.get(container, key, default) if Validate.filled(key) else container

    def _retrieve_cache(self):
        if os.path.exists(self._cache_file):
            return json.loads((lambda f: f.read())(open(self._cache_file)))
        
        return {'meta': {}, 'docs': {}}

    def _save_cache(self, cache):        
        with open(self._cache_file, "w") as f:
            json.dump(cache, f)

    