import json, os, tempfile, base64, random, string
from datetime import datetime, timezone
from urllib.parse import urlencode
from ansible.module_utils.urls import open_url, fetch_url
from ansible.module_utils.basic import env_fallback
from ansible_collections.aybarsm.all.plugins.module_utils.tools import Validate, Filter
import pydash as dot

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
        'api_key': {'type': 'str', 'required': False, '_meta': {'env': True}},
        'path': {'type': 'dict', 'required': False, 'default': {}},
        'query': {'type': 'dict', 'required': False, 'default': {}},
        'header': {'type': 'dict', 'required': False, 'default': {}},
        'body': {'type': 'dict', 'required': False, 'default': {}},
        'form': {'type': 'dict', 'required': False, 'default': {}},

        'validate_certs': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
        'use_proxy': {'type': 'bool', 'required': False, 'default': False, '_meta': {'env': True}},
        'url_username': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'url_password': {'type': 'str', 'required': False, 'default': '', 'no_log': True, '_meta': {'env': True}},
        'http_agent': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'force_basic_auth': {'type': 'str', 'required': False, 'default': '', '_meta': {'env': True}},
        'client_cert': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'client_key': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'ca_path': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'use_gssapi': {'type': 'bool', 'required': False, 'default': False, '_meta': {'env': True}},
        'force': {'type': 'bool', 'required': False, 'default': False, '_meta': {'env': True}},
        'timeout': {'type': 'int', 'required': False, 'default': 10, '_meta': {'env': True}},
        'unix_socket': {'type': 'str', 'required': False, 'default': None, '_meta': {'env': True}},
        'unredirected_headers': {'type': 'list', 'required': False, 'default': None, 'elements': 'str', '_meta': {'env': True}},
        'use_netrc': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
        'decompress': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
        'ciphers': {'type': 'list', 'required': False, 'default': None, 'elements': 'str', '_meta': {'env': True}},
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
        config = Filter.combine({
            'default_arguments': {
                'argument_spec': {},
                'mutually_exclusive': [],
                'required_one_of': [],
                'required_together': [],
                'required_if': [],
                'required_by': {},
                'add_file_common_args': False,
                'supports_check_mode': False,
            },
            'default_params': {},
            'env_fallbacks': {},
            'cache_file': os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json"),
            'descriptions': False,
        }, config, recursive = True, list_merge = 'append_rp')

        self._default_arguments = config['default_arguments'].copy()
        self._default_params = config['default_params'].copy()
        self._descriptions = config['descriptions']
        self._env_fallbacks = config['env_fallbacks']
        self._cache_file = config['cache_file']
        self._params = {}
        self._arguments = {}
        self._swagger = {}
        self._operation = {}
        self._remap = {}
        self._ts = int(datetime.now(timezone.utc).timestamp())

        self._initalise()

    def _initalise(self):
        self._params = {}
        self._arguments = {}
        self._swagger = {}
        self._operation = {}
        self._remap = {}
        self._ts = int(datetime.now(timezone.utc).timestamp())
        argument_spec = ansible_module_swagger_argument_spec()
        mutually_exclusive = ansible_module_swagger_mutually_exclusive()
        required_one_of = ansible_module_swagger_required_one_of()

        if Validate.contains(self._default_params, *['docs_url', 'docs_content', 'docs_file']):
            del argument_spec['docs_url']
            del argument_spec['docs_content']
            del argument_spec['docs_file']
            del argument_spec['docs_validate_certs']
            mutually_exclusive = []
            required_one_of = []

        for arg, defaults in argument_spec.items():
            argument_spec[arg] = defaults
            
            if defaults.get('_meta', {}).get('env', False) and arg in self._env_fallbacks:
                argument_spec[arg]['fallback'] = (env_fallback, [self._env_fallbacks[arg]])
            
            if '_meta' in argument_spec[arg]:
                del argument_spec[arg]['_meta']

        module_args = {
            'argument_spec': argument_spec,
            'mutually_exclusive': mutually_exclusive,
            'required_one_of': required_one_of,
        }

        self._arguments = Filter.combine(module_args, self._default_arguments.copy(), recursive = True, list_merge = 'append_rp')

    def set_operation(self, params):
        self._initalise()
        self._params = Filter.combine(self._default_params.copy(), params, recursive = True)
        cache = self._get_cache()
        expires = int(self.params().get('docs_cache_expires', 0))
        self._arguments['argument_spec'] = Filter.combine(self._arguments['argument_spec'], {
            'path': {'options': {}},
            'query': {'options': {}},
            'header': {'options': {}},
            'body': {'options': {}},
            'form': {'options': {}},
        })
        
        cfg = {
            'url': {
                'base': self.params().get('url_base'),
                'base_stripped': Filter.str_after(Filter.str_after(self.params().get('url_base'), 'https://'), 'http://')
            },
            'hash': {},
        }

        for type in ['url', 'file', 'content']:
            cfg['value'] = self.params().get('docs_' + type, '')
            
            if Validate.filled(cfg['value']):
                cfg['type'] = type
                cfg['hash']['docs'] = Filter.to_md5('|'.join([type, cfg['value']]))
                break
        
        cfg['hash'] = Filter.to_md5('|'.join([type, cfg['value'], cfg['url']['base_stripped']]))

        docs_hash = cache['meta'].get(cfg['hash'])
        if docs_hash and (expires == 0 or  self._ts <= (cache['docs'][docs_hash]['ts'] + expires)):
            self._swagger = cache['docs'][docs_hash]['val']

        if not self._swagger:
            if cfg['type'] == 'content':
                self._swagger = json.loads(cfg['value'])
            elif cfg['type'] == 'file':
                self._swagger = json.loads((lambda f: f.read())(open(cfg['value'])))
            else:
                self._swagger = json.loads(open_url(url = cfg['value'], validate_certs = self.params().get('docs_verify_ssl', True)).read().decode('utf-8'))
            
            docs_hash = Filter.to_md5(json.dumps(self.swagger()))
            cache['docs'][docs_hash] = {'ts': self._ts, 'val': self.swagger()}
            cache['meta'][cfg['hash']] = docs_hash
            self._save_cache(cache)
        
        if self.path() not in self.swagger().get('paths', {}):
            raise ValueError(f"Path {self.path()} not found in Swagger docs")

        if self.method().lower() not in self.swagger()['paths'][self.path()]:
            raise ValueError(f"Method {self.method()} not found for path {self.path()}")
        
        self._operation = self.swagger()['paths'][self.path()][self.method().lower()]
        
        self._build_argument_spec()
    
    def _build_argument_spec(self):
        for param in self.operation().get('parameters', []):
            if '$ref' in param:
                ref = param['$ref'].lstrip('#/parameters/')
                param = self.swagger().get('parameters', {}).get(ref, {})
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
            
            self._arguments['argument_spec'][param_in]['options'][param_name] = spec
            
            if spec['required'] and not self._arguments['argument_spec'][param_in].get('required', False):
                self._arguments['argument_spec'][param_in]['required'] = True
                if 'default' in self._arguments['argument_spec'][param_in]:
                    del self._arguments['argument_spec'][param_in]['default']
        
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
            schema = self.swagger().get('definitions', {}).get(ref, {})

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
        sec_defs = Filter.dict_wo_blank(self.swagger().get('securityDefinitions', {}))
        sec_op = Filter.list_wo_blank(self.operation().get('security', self.swagger().get('security', [])))
        sec_op = list({k for d in sec_op for k in d if k in sec_defs})
        sec_op.append('basicAuth')
        required_one_of = []

        if Validate.blank(sec_op):
            return

        for sec_def_name in sec_op:
            sec_def = sec_defs.get(sec_def_name)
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
                
                self._remap[sec_in + '.' + sec_key] = 'api_key'
                self._arguments['argument_spec']['api_key'] = spec
                
                if len(sec_op) > 1:
                    required_one_of.append('api_key')
            elif sec_type == 'basic':
                specUser = spec.copy()
                specUser['no_log'] = False
                specPwd = spec.copy()

                if self._descriptions:
                    specUser['description'] = 'Username for basic authentication'
                    specPwd['description'] = 'Password for basic authentication'

                self._arguments['argument_spec']['url_username'] = specUser
                self._arguments['argument_spec']['url_password'] = specPwd
                self._arguments['required_together'].append(['url_username', 'url_password'])
                
                if len(sec_op) > 1:
                    required_one_of.append('url_username')
            
        if Validate.filled(required_one_of):
            self._arguments['required_one_of'].append(required_one_of)
            self._arguments['mutually_exclusive'].append(required_one_of)
    
    def make_result(self):
        # params = self._params.copy()
        
        # if Validate.filled(self._remap):
        #     for key, src in self._remap.items():
        #         dot.set_(params, key, dot.get(self.params(), src))
        
        # return params
        return self.params()

        for arg, val in self.params()['path'].items():
            path = self.path().replace(f'{{{arg}}}', str(val))

        url = self.params().get('url_base', '').rstrip('/') + path
        
        for header, target in {'Content-Type': 'consumes', 'Accept': 'produces'}.items():
            if Validate.blank(self.params()['header'].get(header, '')):
                if 'application/json' in self.swagger().get(target, []) or Validate.blank(self.swagger().get(target, [])):
                    self._params['header']['Content-Type'] = 'application/json'
                else:
                    self._params['header']['Content-Type'] = self.swagger().get(target, [])[0]

        # Execute request
        resp, info = fetch_url(
            module = module,
            url = url,
            headers = params.get('header', {}),
            method = self.method().upper(),
            data = params.get('body', {}),
            use_proxy = params.get('use_proxy'),
            force = params.get('force', False),
            timeout = params.get('timeout', 10),
            use_gssapi = params.get('use_gssapi', False),
            unix_socket = params.get('unix_socket'),
            ca_path = params.get('ca_path'),
            unredirected_headers = params.get('unredirected_headers'),
            decompress = params.get('decompress', True),
            ciphers = params.get('use_proxy'),
            use_netrc = params.get('use_netrc', True),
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

        changed = self.method() not in ['GET', 'HEAD', 'OPTIONS']

        return {
            'changed': changed,
            'result': result
        }
    
    def arguments(self):
        return self._arguments
    
    def params(self):
        return self._params
    
    def swagger(self):
        return self._swagger

    def operation(self):
        return self._operation

    def method(self):
        return self._params.get('request_method', '')

    def path(self):
        return self._params.get('request_path', '')

    def _get_cache(self):
        if os.path.exists(self._cache_file):
            return json.loads((lambda f: f.read())(open(self._cache_file)))
        
        return {'meta': {}, 'docs': {}}

    def _save_cache(self, cache):        
        with open(self._cache_file, "w") as f:
            json.dump(cache, f)

    