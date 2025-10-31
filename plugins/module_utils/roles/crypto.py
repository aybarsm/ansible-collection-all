import re, json, random
import stat
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Crypto(PluginAction):
    _CONF = {
        'x509': {
            'mod_map': {
                'private_key': {
                    'master': '_private_key',
                    'file': 'path',
                },
                'csr': {
                    'master': '_csr',
                    'file': 'path',
                }, 
                'cert': {
                    'file': 'path',
                }, 
                'chain': {
                    'master': '_chain',
                    'file': 'dest'
                },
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
    
    def _get_x509_defaults(self, cfg: Fluent)-> dict:
        ret = cfg.get('x509_defaults_cert', {})
        ret['_private_key'] = self._template(cfg.get('x509_defaults_private_key', {}))
        ret['_csr'] = self._template(cfg.get('x509_defaults_csr', {}))
        return ret
    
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

        certs = list(Data.map(
            self._resolve_certs_x509_auto(cfg) + cfg.get('x509_certs', []),
            lambda cert: self._prepare_x509_cert(cert, cfg, files_found)
        ))
        
        # random.shuffle(certs)
        self._resolve_certs_x509_actions(certs, cfg, files_found)
    
    def _resolve_certs_x509_actions(self, certs: list, cfg: Fluent, files_found: list)-> None:
        done_ = []

        for idx, cert_main in enumerate(certs):
            provider = Data.get(certs[idx], 'provider')
            provider_rev = 'ownca' if provider == 'selfsigned' else ('selfsigned' if provider == 'ownca' else None)
            
            if Validate.filled(provider_rev):
                certs[idx] = Data.reject(
                    certs[idx],
                    lambda value, key: str(key).startswith(f'{provider_rev}_')
                )
            
            common_name = Data.get(certs[idx], '_csr.common_name')

            adjust_dates = Validate.is_truthy(Helper.first_filled(
                Data.get(certs[idx], '_auto_adjust_dates'),
                cfg.get('x509_auto_adjust_dates')
            ))

            renew_days = Helper.first_filled(
                Data.get(certs[idx], '_auto_renew_days'),
                cfg.get('x509_auto_renew_days')
            )

            if renew_days != None and (not Validate.is_int(renew_days) or renew_days < 1):
                raise ValueError(f'Auto renew days must be integer and higer than 1 for X509 [{common_name}] cert.')

            [root, intermediate] = self._resolve_cert_x509_chain(certs[idx], certs)

            if Validate.filled(root.get('path')):
                Data.append(certs[idx], '_chain.root_certificates', root.get('path'), unique=True)
            
            if Validate.filled(intermediate.get('path')):
                Data.append(certs[idx], '_chain.intermediate_certificates', intermediate.get('path'), unique=True)

            parent = Helper.first_filled(intermediate, root)
            if provider == 'ownca' and parent:
                Data.set(certs[idx], 'ownca_path', Data.get(parent, 'path'))
                Data.set(certs[idx], 'ownca_privatekey_path', Data.get(parent, '_csr.privatekey_path'))
                
            for lev, cert in enumerate([root, intermediate, certs[idx]]):
                if Validate.blank(cert):
                    continue

                common_name = Data.get(cert, '_csr.common_name')
                
                if self._exists_cert(cert) and not self._exists_private_key(cert):
                    raise ValueError(f'X509 cert [{common_name}] exists without a private key!')

                if self._path_private_key(cert) not in done_ and not self._exists_private_key(cert):
                    private_key = Data.get(cert, '_private_key')
                    Data.set(private_key, '_meta.mod', 'pivate_key')
                    self._append('ret.actions', Helper.copy(private_key))
                
                if self._path_csr(cert) not in done_ and not self._exists_csr(cert):
                    csr = Data.get(cert, '_csr')
                    Data.set(csr, '_meta.mod', 'csr')
                    self._append('ret.actions', Helper.copy(csr))
                
                # if not cert_exists:
                #     cert_ = Data.all_except(cert, meta=True)
                #     Data.set(cert_, '_meta.mod', 'cert')
                #     self._append('ret.actions', Helper.copy(cert_))

                
                # not_after = Data.get(cert, f'{cert['provider']}_not_after')
                # not_before = Data.get(cert, f'{cert['provider']}_not_before')

            #     for mod, cfg in Crypto._CONF['x509']['mod_map'].items():
            #         master = cfg.get('master')
            #         has_master = Validate.filled(master)

            #         if has_master and master not in lev_cert:
            #             continue
                    
            #         path_key = f'{master}.{cfg['file']}' if has_master else cfg['file']
            #         file_ = Data.get(cert, path_key)
                    
            #         if Validate.blank(file_) or file_ in done_:
            #             continue

            #         if file_ in files_found:
            #             done_.append(file_)
            #             continue
                    
            #         entry = Helper.copy(lev_cert[master] if has_master else Data.all_except(lev_cert, meta=True))
            #         Data.set(entry, '_meta.mod', mod)

            #         self._append(f'ret.actions', entry)
        
        # self._set('ret.certs', certs)

    @staticmethod
    def _resolve_cert_x509_chain(cert: Mapping, certs: list)-> list:
        common_name = Data.get(cert, '_csr.common_name')
        if Validate.blank(common_name):
            raise ValueError('CSR common name cannot be blank for a X509 cert.')

        root = {}
        intermediate = {}
        
        provider = Data.get(cert, 'provider')
        parent_name = Data.get(cert, '_parent')
        if provider == 'selfsigned' or Validate.blank(parent_name):
            return [root, intermediate]

        root = Data.first(
            certs,
            lambda entry: Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        )

        intermediate = Data.first(
            certs,
            lambda entry: Data.get(entry, 'provider') == 'ownca' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        )
        
        if Validate.blank(root) and Validate.filled(intermediate) and Validate.filled(intermediate.get('_parent')):
            root = Data.first(
                certs,
                lambda entry: Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == intermediate.get('_parent'),
                default={},
            )

        return [root, intermediate]
    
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
    
    def _prepare_x509_cert(self, cert: Mapping, cfg: Fluent, files_found: list)-> Mapping:
        cert = dict(cert)
        defaults = self._get_x509_defaults(cfg)

        if Validate.is_falsy(Data.get(cert, '_meta.defaults.private_key')):
            del defaults['_private_key']
        
        if Validate.is_falsy(Data.get(cert, '_meta.defaults.csr')):
            del defaults['_csr']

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
        path_private_key = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_privatekey')}')
        path_csr = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_csr')}')
        path_chain = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_chain')}')

        implement = {
            'path': path_cert,
            'privatekey_path': path_private_key,
            'csr_path': path_csr,
            '_private_key': {
                'path': path_private_key,
            },
            '_csr': {
                'path': path_csr,
                # 'privatekey_path': path_private_key,
            },
            '_chain': {
                'dest': path_chain,
            },
            '_meta': {
                'require': {
                    'chain': Validate.filled(Data.get(cert, '_parent')),
                },
                'exists': {
                    'private_key': path_private_key in files_found,
                    'csr': path_csr in files_found,
                    'cert': path_cert in files_found,
                    'chain': path_chain in files_found,
                }
            }
        }

        cert = Data.combine(cert, implement, recursive=True)

        if not self._require_chain(cert):
            Data.forget(cert, '_chain')
        
        return cert

    def _resolve_certs_x509_auto(self, cfg: Fluent)-> list:
        defaults = self._get_x509_defaults(cfg)
        Data.set(defaults, '_meta.defaults.private_key', False)
        Data.set(defaults, '_meta.defaults.csr', False)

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
                'selfsigned_not_after': '+7300d',
                'selfsigned_not_before': '+0s',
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
                'ownca_not_after': '+3650d',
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

    @staticmethod
    def _require_chain(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_meta.require.chain'))
    
    @staticmethod
    def _exists_private_key(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_meta.exists.private_key'))
    
    @staticmethod
    def _exists_csr(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_meta.exists.csr'))
    
    @staticmethod
    def _exists_cert(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_meta.exists.cert'))

    @staticmethod
    def _exists_chain(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_meta.exists.chain'))
    
    @staticmethod
    def _path_private_key(cert: Mapping)-> str:
        return Data.get(cert, 'privatekey_path')

    @staticmethod
    def _path_csr(cert: Mapping)-> str:
        return Data.get(cert, '_csr.path')
    
    @staticmethod
    def _path_cert(cert: Mapping)-> str:
        return Data.get(cert, 'path')
    
    @staticmethod
    def _path_chain(cert: Mapping)-> str:
        return Data.get(cert, '_chain.dest')

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        
        if op == 'certs_x509':
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret

    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore