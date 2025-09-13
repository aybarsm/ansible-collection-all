import json, os, tempfile, base64, random, string
from urllib.parse import urlencode
from ansible.module_utils.urls import open_url, fetch_url
from ansible.module_utils.basic import env_fallback
from ansible_collections.aybarsm.all.plugins.module_utils.tools import Validate, Filter
from datetime import datetime, timezone

def ansible_module_swagger_argument_spec():
    return {
        'url_base': {'type': 'str', 'required': True, '_meta': {'env': True}},
        'validate_certs': {'type': 'bool', 'required': False, 'default': True, '_meta': {'env': True}},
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
    }

class AnsibleModuleSwagger:
    def __init__(self, config = {}):
        self.config = Filter.combine({
            'default_arguments': {},
            'env_fallbacks': {},
            'cache_file': os.path.join(tempfile.gettempdir(), "ansible_module_swagger.json"),
        }, config, recursive = True)

        self.params = {}
        self.method = None
        self.path = None
        self.swagger = None
    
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
            ['docs_url', 'docs_content', 'docs_file'],
            ['docs_content', 'docs_file', 'docs_validate_certs'],
        ])
        
        if 'required_one_of' not in module_args:
            module_args['required_one_of'] = []
        
        module_args['required_one_of'].extend([
            ['docs_url', 'docs_content', 'docs_file']
        ])

        return module_args

    def _get_cache(self):
        if os.path.exists(self.config['cache_file']):
            with open(self.config['cache_file']) as f:
                return json.load(f)
        
        return {'meta': {}, 'docs': {}}

    def _save_cache(self, cache):        
        with open(self.config['cache_file'], "w") as f:
            json.dump(cache, f)

    def get_final_module_arguments(self, params):
        ts = int(datetime.now(timezone.utc).timestamp())
        self.params = params
        self.method = params.get('request_method')
        self.path = params.get('request_path')
        self.swagger = None
        cache = self._get_cache()
        expires = int(self.params.get('docs_cache_expires', 0))

        cfg = {
            'url': {
                'base': self.params.get('url_base'),
                'base_stripped': Filter.str_after(Filter.str_after(self.params.get('url_base'), 'https://'), 'http://')
            },
            'hash': {},
        }

        for type in ['url', 'file', 'content']:
            cfg['value'] = self.params.get('docs_' + type, None)
            
            if Validate.filled(cfg['value']):
                cfg['type'] = type
                cfg['hash']['docs'] = Filter.to_md5('|'.join([type, cfg['value']]))
                break
        
        cfg['hash'] = Filter.to_md5('|'.join([type, cfg['value'], cfg['url']['base_stripped']]))

        docs_hash = cache['meta'].get(cfg['hash'])
        if docs_hash and (expires == 0 or  ts <= (cache['docs'][docs_hash]['ts'] + expires)):
            self.swagger = cache['docs']['val'][docs_hash]

        if not self.swagger:
            if cfg['type'] == 'content':
                self.swagger = cfg['value']
            elif cfg['type'] == 'file':
                self.swagger = (lambda f: f.read())(open(cfg['value']))
            else:
                self.swagger = open_url(url = cfg['value'], validate_certs = self.params.get('docs_verify_ssl')).read().decode('utf-8')
            
            docs_hash = Filter.to_md5(self.swagger)
            self.swagger = json.loads(self.swagger)
            cache['docs'][docs_hash] = {'ts': ts, 'val': self.swagger}
            cache['meta'][cfg['hash']] = docs_hash
            self._save_cache(cache)
        
        return self.swagger