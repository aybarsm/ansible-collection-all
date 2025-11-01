import re, json, random
import stat
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Crypto(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        
    def get_result(self, module: Optional[ActionBase] = None):
        self._module = module

        if self.is_op('certs_x509'):
            self.certs_x509()

        return self._('ret', {})
    
    def certs_x509(self)-> None:
        cfg = self._get_role_cfg()
        
        self._validate_data_path()
        
        for cert in (self._resolve_certs_x509_auto() + cfg.get('x509_certs', [])):
            self._resolve_cert_x509(cert)
        
        self._resolve_certs_x509_hierarchy()
        
        self._resolve_certs_x509_actions()
        self._set('ret.certs', self._('certs.x509', {}))
    
    def _resolve_certs_x509_actions(self)-> None:
        cfg = self._get_role_cfg()
        certs = self._('certs.x509', {})
        done_ = []

        for cert_hash, cert in certs.items():
            
            

    #     for cert_key, cert_main in enumerate(certs):
            
            
    #         common_name = Data.get(certs[cert_key], '_csr.common_name')

            # adjust_dates = Validate.is_truthy(Helper.first_filled(
            #     Data.get(certs[cert_key], '_auto_adjust_dates'),
            #     cfg.get('x509_auto_adjust_dates')
            # ))

            

   

    #         [root_key, intermediate_key] = self._resolve_cert_x509_chain(certs[cert_key], certs)
    #         root = certs[root_key] if root_key else {}
    #         intermediate = certs[intermediate_key] if intermediate_key else {}

    #         if Validate.filled(root.get('path')):
    #             Data.append(certs[cert_key], '_chain.root_certificates', root.get('path'), unique=True)
            
    #         if Validate.filled(intermediate.get('path')):
    #             Data.append(certs[cert_key], '_chain.intermediate_certificates', intermediate.get('path'), unique=True)

    #         parent = Helper.first_filled(intermediate, root)
    #         if parent and provider == 'ownca':
    #             Data.set(certs[cert_key], 'ownca_path', Data.get(parent, 'path'))
    #             Data.set(certs[cert_key], 'ownca_privatekey_path', Data.get(parent, '_csr.privatekey_path'))
                
    #         for lev, idx in enumerate([root_key, intermediate_key, cert_key]):
    #             if Validate.blank(idx):
    #                 continue
                
    #             provider = Data.get(certs[idx], 'provider')
    #             common_name = Data.get(certs[idx], '_csr.common_name')
                
    #             if self._exists_cert(certs[idx]) and not self._exists_private_key(certs[idx]):
    #                 raise ValueError(f'X509 cert [{common_name}] exists without a private key!')

    #             if self._path_private_key(certs[idx]) not in done_ and not self._exists_private_key(certs[idx]):
    #                 private_key = Data.get(certs[idx], '_private_key')
    #                 Data.set(private_key, '_meta.mod', 'private_key')
    #                 self._append('ret.actions', Helper.copy(private_key))
    #                 done_.append(self._path_private_key(certs[idx]))
                
    #             if self._path_csr(certs[idx]) not in done_ and not self._exists_csr(certs[idx]):
    #                 csr = Data.get(certs[idx], '_csr')
    #                 Data.set(csr, '_meta.mod', 'csr')
    #                 self._append('ret.actions', Helper.copy(csr))
    #                 done_.append(self._path_csr(certs[idx]))
                
    #             if self._path_cert(certs[idx]) in done_:
    #                 continue

    #             if adjust_dates:
                    # not_before_key = f'{provider}_not_before'
                    # not_after_key = f'{provider}_not_after'
                    # not_before = Data.get(certs[idx], not_before_key, '+0s')
                    # not_after = Data.get(certs[idx], not_after_key)

    #                 if not self._is_validty_resolved(certs[idx]):

    #                     Data.set(certs[idx])
                    
                
    #             if self._exists_cert(certs[idx]):
    #                 cert_info = self._get_cert_info(certs[idx])
                
            
                
                
                # if not cert_exists:
                #     cert_ = Data.all_except(cert, meta=True)
                #     Data.set(cert_, '_meta.mod', 'cert')
                #     self._append('ret.actions', Helper.copy(cert_))

                
                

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

    def _resolve_certs_x509_hierarchy(self)-> None:
        certs = self._('certs.x509', {})
        for cert_hash, cert in certs.items():
            common_name = Data.get(cert, '_csr.common_name')
            if Validate.blank(common_name):
                raise ValueError('CSR common name cannot be blank for a X509 cert.')
            
            provider = Data.get(cert, 'provider')
            parent_name = Data.get(cert, '_parent')
            if provider == 'selfsigned' or Validate.blank(parent_name):
                continue
            
            root = Data.first(
                list(certs.values()),
                lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == parent_name,
                default={},
            )

            intermediate = {}
            if Validate.blank(root):
                intermediate = Data.first(
                    list(certs.values()),
                    lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'ownca' and Data.get(entry, '_csr.common_name') == parent_name,
                    default={},
                )
            
            intermediate_root = {}
            if Validate.blank(root) and Validate.filled(intermediate) and Validate.filled(Data.get(intermediate, '_parent')):
                root = Data.first(
                    list(certs.values()),
                    lambda entry: Data.get(entry, '_csr.common_name') not in [common_name, Data.get(intermediate, '_csr.common_name')] and Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == Data.get(intermediate, '_parent'),
                    default={},
                )

            self._set(f'certs.x509.{cert_hash}._root', Data.get(root, '_hash'))
            self._set(f'certs.x509.{cert_hash}._intermediate', Data.get(intermediate, '_hash'))
            self._set(f'certs.x509.{cert_hash}._intermediate_root', Data.get(intermediate_root, '_hash'))

    def _resolve_cert_x509(self, cert: Mapping)-> None:
        cfg = self._get_role_cfg()
        files_found = self._find_files()
        cert = dict(cert)
        defaults = cfg.get('x509_defaults')

        if Validate.is_falsy(Data.get(cert, '_defaults_skip.private_key')):
            del defaults['_private_key']
        
        if Validate.is_falsy(Data.get(cert, '_defaults_skip.csr')):
            del defaults['_csr']

        cert = Data.combine(defaults, cert, recursive=True)
        common_name = Data.get(cert, '_csr.common_name')
        if Validate.blank(common_name):
            raise ValueError('CSR common name cannot be blank for a X509 cert.')
        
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
        provider = Data.get(cert, 'provider')
        provider_rev = 'ownca' if provider == 'selfsigned' else ('selfsigned' if provider == 'ownca' else None)
        data_path = cfg.get('x509_path_data')
        path_cert = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_cert')}')
        path_private_key = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_privatekey')}')
        cert_hash = Str.to_md5(f'{path_cert}|{path_private_key}')
        path_csr = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_csr')}')
        path_chain = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_chain')}')
        is_date_adjust = Validate.is_truthy(Helper.first_filled(
            Data.get(cert, '_auto_adjust_dates'),
            cfg.get('x509_auto_adjust_dates')
        ))
        auto_renew_days = Helper.first_filled(
            Data.get(cert, '_auto_renew_days'),
            cfg.get('x509_auto_renew_days')
        )

        if auto_renew_days != None and (not Validate.is_int(auto_renew_days) or auto_renew_days < 1):
            raise ValueError(f'Auto renew days must be integer and higer than 1 for X509 [{common_name}] cert.')
        else:
            auto_renew_days = -1 if auto_renew_days == None else int(auto_renew_days)

        implement = {
            'path': path_cert,
            'privatekey_path': path_private_key,
            'csr_path': path_csr,
            '_file': file_,
            '_auto_renew_days': auto_renew_days,
            '_private_key': {
                'path': path_private_key,
            },
            '_csr': {
                'path': path_csr,
            },
            '_chain': {
                'dest': path_chain,
            },
            '_hash': cert_hash,
            '_root': None,
            '_intermediate': None,
            '_intermediate_root': None,
            '_require': {
                'chain': Validate.filled(Data.get(cert, '_parent')),
            },
            '_is': {
                'date_adjust': is_date_adjust,
                'date_adjusted': False,
            },
            '_exists': {
                'private_key': path_private_key in files_found,
                'csr': path_csr in files_found,
                'cert': path_cert in files_found,
                'chain': path_chain in files_found,
            }
        }

        cert = Data.combine(cert, implement, recursive=True)

        if not self._require_chain(cert):
            Data.forget(cert, '_chain')
        
        if Validate.filled(provider_rev):
            cert = Data.reject(
                cert,
                lambda value, key: str(key).startswith(f'{provider_rev}_')
            )

        if is_date_adjust:
            Data.set(
                cert,
                f'{provider}_not_before',
                Helper.crypto_get_relative_time_option(
                    input_string = Data.get(cert, f'{provider}_not_before', '+0s'),
                    input_name = f'{provider}_not_before'
                )
            )
            Data.set(
                cert,
                f'{provider}_not_after',
                Helper.crypto_get_relative_time_option(
                    input_string = Data.get(cert, f'{provider}_not_after'),
                    input_name = f'{provider}_not_after'
                )
            )
        
        self._set(f'certs.x509.{cert_hash}', Helper.copy(cert))

    def _resolve_certs_x509_auto(self)-> list:
        cfg = self._get_role_cfg()
        defaults = cfg.get('x509_defaults')
        Data.set(defaults, '_defaults_skip.private_key', True)
        Data.set(defaults, '_defaults_skip.csr', True)

        blrm_facts = self._template(self.vars('blrm__facts', {}))
        blrm_ips = Data.get(blrm_facts, 'ip', [])
        ret = []

        for ca_type in ['root', 'intermediate']:
            item = cfg.get(f'x509_ca_{ca_type}', {})
            if Validate.blank(item):
                continue

            item = Data.combine(defaults, item, recursive=True)
            Data.forget(item, '_csr.extended_key_usage')
            ret.append(Helper.copy(item))
        
        for server in self.vars('groups._remote', []):
            item = {
                'state': 'present',
                'provider': 'ownca',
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
    def _require_chain(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_require.chain'))
    
    @staticmethod
    def _exists_private_key(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.private_key'))
    
    @staticmethod
    def _exists_csr(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.csr'))
    
    @staticmethod
    def _exists_cert(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.cert'))

    @staticmethod
    def _exists_chain(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.chain'))
    
    @staticmethod
    def _has_root(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_root'))
    
    @staticmethod
    def _has_intermediate(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_intermediate'))
    
    @staticmethod
    def _has_intermediate_root(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_intermediate_root'))
    
    @staticmethod
    def _is_date_adjust(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.date_adjust'))
    
    @staticmethod
    def _is_date_adjusted(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.date_adjusted'))
    
    @staticmethod
    def _is_auto_renew(cert: Mapping)-> bool:
        return Data.get(cert, '_auto_renew_days') > -1
    
    @staticmethod
    def _is_validty_resolved(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_resolved.validty'))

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
    
    def _get_role_cfg(self)-> Fluent:
        if self._filled('role.cfg'):
            return Fluent(self._('role.cfg'))
        
        cfg = {}
        for var_name, var_value in self.vars(default = {}).items():
            var_name = str(var_name)
            cfg_key = Str.chop_start(var_name, 'crypto__')
            if not var_name.startswith('crypto__') or cfg_key.startswith('acme_'):
                continue
            
            Data.set(cfg, cfg_key, self._template(var_value))

        self._set('role.cfg', Helper.copy(cfg))

        return Fluent(cfg)
    
    def _get_cert_info(self, cert: Mapping):
        return self._module._execute_module( #type: ignore
            module_name = 'community.crypto.x509_certificate_info',
            module_args = {
                'path': cert.get('path'),
            },
            task_vars = self.vars()
        )

    def _get_data_path(self, x509: bool = True)-> str:
        cfg = self._get_role_cfg()
        return cfg.get('x509_path_data', '') if x509 else cfg.get('acme_path_data', '')

    def _validate_data_path(self, x509: bool = True):
        cfg = self._get_role_cfg()
        data_path = self._get_data_path(x509)
        message_prefix = 'x509' if x509 else 'Acme'
        if Validate.blank(data_path):
            raise AnsibleActionFail(f'{message_prefix} data path cannot be blank.')

        data_path_stat = self._module._execute_module( #type: ignore
            module_name = 'ansible.builtin.stat',
            module_args = {
                'path': data_path,
            },
            task_vars = self.vars()
        )

        if Validate.is_falsy(Data.get(data_path_stat, 'stat.exists', False)):
            raise AnsibleActionFail(f'{message_prefix} data path [{data_path}] does not exist.')

        if Validate.is_falsy(Data.get(data_path_stat, 'stat.isdir', False)):
            raise AnsibleActionFail(f'{message_prefix} data path [{data_path}] is not a directory.')
    
    def _find_files(self, x509: bool = True):
        cfg = self._get_role_cfg()
        data_path = self._get_data_path(x509)
        data_path_hash = Str.to_md5(data_path)
        if self._(f'files.{data_path_hash}.resolved') == True:
            return self._(f'files.{data_path_hash}.found', [])
        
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

        self._set(f'files.{data_path_hash}.found', list(Data.pluck(files_find.get('files', []), 'path')))
        self._set(f'files.{data_path_hash}.resolved', True)

        return self._(f'files.{data_path_hash}.found', [])

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        
        if op == 'certs_x509':
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret

    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore