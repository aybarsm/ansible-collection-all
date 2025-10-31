import re, json, random
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Crypto(PluginAction):
    _CONF = {
        'x509': {
            'req_map': {
                'private_key': '_private_key.path', 
                'csr': '_csr.path', 
                'cert': 'path', 
                'chain': '_chain.dest',
            }
        }
    }
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        
    def get_result(self, module: Optional[ActionBase] = None):
        self._module = module

        if self.is_op('certs_x509'):
            self.certs_x509()

        return self._('ret', {})
    
    def certs_x509(self)-> None:
        cfg = Fluent()
        for var_name, var_value in self.vars(default = {}).items():
            var_name = str(var_name)
            cfg_key = Str.chop_start(var_name, 'crypto__')
            if not var_name.startswith('crypto__') or cfg_key.startswith('acme_'):
                continue

            cfg.set(cfg_key, self._template(var_value))
        
        data_path = cfg.get('x509_path_data')
        if Validate.blank(data_path):
            raise AnsibleActionFail('x509 data path cannot be blank.')

        data_path_stat = self._module._execute_module( #type: ignore
            module_name = 'ansible.builtin.stat',
            module_args = {
                'path': data_path,
            },
            task_vars = self.vars()
        )

        if Validate.is_falsy(Data.get(data_path_stat, 'stat.exists', False)):
            raise AnsibleActionFail(f'x509 data path [{data_path}] does not exist.')

        if Validate.is_falsy(Data.get(data_path_stat, 'stat.isdir', False)):
            raise AnsibleActionFail(f'x509 data path [{data_path}] is not a directory.')
        
        file_exts = dict(Data.map(
            cfg.only_with(
                'file_ext_cert', 
                'file_ext_chain', 
                'file_ext_csr', 
                'file_ext_privatekey', 
                default={},
            ), 
            lambda value, key: [
                Str.chop_start(key, 'file_ext_'), 
                str(value).strip().lstrip('.').strip()
            ],
            with_keys = True,
        ))

        certs = list(Data.map(
            self._resolve_certs_x509_auto() + cfg.get('x509_certs', []),
            lambda cert: self._prepare_x509_cert(cert, cfg)
        ))

        file_exts_regex = list(set(map(lambda file_ext: re.escape(file_ext), list(file_exts.values())))) #type: ignore

        module_args = {
            'paths': data_path,
            'follow': True,
            'file_type': 'file',
            'patterns': f'.*\\.({'|'.join(file_exts_regex)})$',
            'use_regex': True,
        }
    
        files_find = self._module._execute_module( #type: ignore
            module_name = 'ansible.builtin.find',
            module_args = module_args,
            task_vars = self.vars()
        )

        files_found = list(Data.pluck(files_find.get('files', []), 'path'))
        
        random.shuffle(certs)
        self._resolve_certs_x509_stages(certs, files_found)

        # self._set('ret', {
        #     'certs': self._('x509.certs', []),
        #     # 'ok': 'ok',
        #     # 'certs': certs,
        #     # 'files_found': files_found,
        #     # 'stages': stages,
        # })
    
    def _resolve_certs_x509_stages(self, certs: list, files_found: list)-> None:
        done_ = []

        for idx, cert in enumerate(certs):
            [roots, intermediates] = self._resolve_cert_x509_chain(cert, certs)

            root_paths = Data.pluck(roots, 'path')
            intermediate_paths = Data.pluck(intermediates, 'path')

            if Validate.filled(root_paths):
                Data.append(certs[idx], '_chain.root_certificates', root_paths, extend=True, unique=True)
            
            if Validate.filled(intermediate_paths):
                Data.append(certs[idx], '_chain.intermediate_certificates', intermediate_paths, extend=True, unique=True)
            
            for lev, lev_certs in enumerate([roots, intermediates, [cert]]):
                for lev_cert in lev_certs:
                    for req, path_key in Crypto._CONF['x509']['req_map'].items():
                        path = Data.get(cert, path_key)
                        
                        if Validate.blank(path) or path in done_:
                            continue

                        if path in files_found:
                            done_.append(path)
                            continue
                        
                        self._append(f'ret.')
                        
            
            # if Validate.filled(intermediates):
            #     intermediate_paths = Data.pluck(intermediates, 'path')
            #     Data.append(certs[idx], '_chain.intermediate_certificates', intermediates['path'])
            
            # if Validate.filled(intermediate):
            #     Data.append(certs[idx], '_chain.intermediate_certificates', intermediate['path'])

            # for stage, item in enumerate([root, intermediate, cert]):
            #     reqs = self._resolve_cert_x509_requirements(item, files_found)



        self._set('x509.certs', Helper.copy(certs))

    @staticmethod
    def _resolve_cert_x509_chain(cert: Mapping, certs: list)-> list:
        common_name = Data.get(cert, '_csr.common_name')
        if Validate.blank(common_name):
            raise ValueError('CSR common name cannot be blank for a X509 cert.')

        roots = []
        intermediates = []
        
        provider = Data.get(cert, 'provider')
        parent_name = Data.get(cert, '_parent')
        if provider == 'selfsigned' or Validate.blank(parent_name):
            return [roots, intermediates]

        roots = Data.where(
            certs,
            lambda entry: Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == parent_name,
            default=[],
        )

        intermediates = Data.where(
            certs,
            lambda entry: Data.get(entry, 'provider') == 'ownca' and Data.get(entry, '_csr.common_name') == parent_name,
            default=[],
        )
        
        if Validate.blank(roots) and Validate.filled(intermediates):
            intermediates_root_names = Data.where(
                Data.pluck(intermediates, '_parent'),
                lambda entry: Validate.filled(entry),
                default = [],
            )
            if Validate.filled(intermediates_root_names):
                roots = Data.where(
                    certs,
                    lambda entry: Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') in intermediates_root_names,
                    default=[],
                )

        return [roots, intermediates]
    
    @staticmethod
    def _resolve_cert_x509_requirements(cert: Mapping, files_found: list)-> dict:
        ret = {}

        if Validate.blank(cert):
            return {}

        for req, pat_key in Crypto._CONF['x509']['req_map'].items():
            path = Data.get(cert, pat_key)
            if Validate.filled(path) and path not in files_found:
                ret[req] = path
        
        return ret
    
    def _prepare_x509_cert(self, cert: Mapping, cfg: Fluent)-> Mapping:
        cert = dict(cert)
        defaults_privatekey = cfg.get('x509_defaults_privatekey', {})
        defaults_csr = cfg.get('x509_defaults_csr', {})
        defaults = {}

        if not Validate.is_falsy(Data.get(cert, '_meta.defaults.private_key')):
            defaults['_private_key'] = Helper.copy(defaults_privatekey)
        
        if not Validate.is_falsy(Data.get(cert, '_meta.defaults.csr')):
            defaults['_csr'] = Helper.copy(defaults_csr)

        cert = Data.combine(defaults, cert, recursive=True)
        file_ = Data.get(cert, '_file')

        if Validate.blank(file_):
            file_ = Data.get(cert, '_csr.common_name')
            file_ = re.sub(r'[^A-Za-z0-9._-]', '', str(file_).lower())

            if Validate.blank(file_):
                raise AnsibleActionFail(f'Could not resolve x509 cert file name: {json.dumps(cert)}')
            
            extended_key_usage = Data.get(cert, '_csr.extended_key_usage', [])
            if Validate.contains(extended_key_usage, 'serverAuth', 'clientAuth', all=True):
                file_ = f'mixed.{file_}'
            elif 'serverAuth' in extended_key_usage:
                file_ = f'server.{file_}'
            elif 'clientAuth' in extended_key_usage:
                file_ = f'client.{file_}'
        
        file_ = str(file_).strip().strip('.').strip()
        
        exists = Data.first(
            self._('ret.actions', []),
            lambda entry: Data.get(entry, '_file') == file_
        )

        if Validate.filled(exists):
            raise AnsibleActionFail(f'Duplicate x509 cert file: {file_}')
        
        Data.set(cert, '_file', file_)

        data_path = cfg.get('x509_path_data')
        path_cert = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_cert')}')
        path_privatekey = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_privatekey')}')
        path_csr = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_csr')}')
        path_chain = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_chain')}')

        implement = {
            'path': path_cert,
            'privatekey_path': path_privatekey,
            'csr_path': path_csr,
            '_private_key': {
                'path': path_privatekey,
            },
            '_csr': {
                'path': path_csr,
                'privatekey_path': path_privatekey,
            },
            '_chain': {
                'dest': path_chain,
            }
        }

        cert = Data.combine(cert, implement, recursive=True)

        if Validate.blank(Data.get(cert, '_parent')):
            Data.forget(cert, '_chain')
        
        return cert

    def _resolve_certs_x509_auto(self)-> list:
        defaults_privatekey = self._template(self.vars('crypto__x509_defaults_privatekey', {}))
        defaults_csr = self._template(self.vars('crypto__x509_defaults_csr', {}))
        defaults = {
            '_private_key': Helper.copy(defaults_privatekey),
            '_csr': Helper.copy(defaults_csr),
            '_meta': {
                'defaults': {
                    'private_key': False,
                    'csr': False,
                }
            }
        }
        blrm_facts = self._template(self.vars('blrm__facts', {}))
        blrm_ips = Data.get(blrm_facts, 'ip', [])
        ret = []
        for item in self._get_x509_ca_certs():
            item = Data.combine(defaults, item, recursive=True)
            Data.forget(item, '_csr.extended_key_usage')
            ret.append(Helper.copy(item))
        
        for server in self.vars('groups._remote', []):
            item = {
                'state': 'present',
                'provider': 'ownca',
                '_parent': 'BLRM - CA - Intermediate',
                '_file': f'server.{server}',
                '_csr': {
                    'common_name': server,
                },
            }

            item = Data.combine(defaults, item, recursive=True)
            Data.set(item, '_csr.extended_key_usage', ['serverAuth'])
            subject_alt_names = [
                'DNS:' + Str.finish(server, '.blrm'),
                'DNS:localhost',
                'IP:127.0.0.1',
                'IP:::1',
            ]
            
            ips = Data.where(
                blrm_ips, 
                lambda entry: Data.get(entry, 'host', '') == server
            )
            for ip in ips:
                ip_fqdn = Data.get(ip, 'fqdn', '')
                ip_subject_dns = 'DNS:' + ip_fqdn
                if Validate.filled(ip_fqdn) and ip_subject_dns not in subject_alt_names:
                    subject_alt_names.append(ip_subject_dns)
                
                ip_addr = Data.get(ip, '_.addr', '')
                ip_subject_ip = 'IP:' + ip_addr
                if Validate.filled(ip_addr) and ip_subject_ip not in subject_alt_names:
                    subject_alt_names.append(ip_subject_ip)

            Data.set(item, '_csr.subject_alt_name', subject_alt_names)
            
            ret.append(Helper.copy(item))

            # FIXME: Single cert for debug
            break

        return ret
    
    @staticmethod
    def _get_x509_ca_certs()-> list:
        return [
            {
                'provider': 'selfsigned',
                '_file': 'ca.root',
                '_private_key': {
                    'type': 'RSA',
                    'size': 4096,
                },
                '_csr': {
                    'common_name': 'BLRM - CA - Root',
                    'key_usage': [
                        'keyCertSign', 
                        'cRLSign',
                    ],
                    'basic_constraints': [
                        'CA:TRUE',
                    ],
                },
            },
            {
                'provider': 'ownca',
                'ownca_not_after': '+824d',
                'ownca_not_before': '+0s',
                '_parent': 'BLRM - CA - Root',
                '_file': 'ca.intermediate',
                '_private_key': {
                    'type': 'RSA',
                    'size': 4096,
                }, 
                '_csr': {
                    'common_name': 'BLRM - CA - Intermediate',
                    'key_usage': [
                        'keyCertSign', 
                        'cRLSign',
                    ],
                    'basic_constraints': [
                        'CA:TRUE',
                        'pathlen:1',
                    ],
                }
            },
        ]

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        
        if op == 'certs_x509':
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret

    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore