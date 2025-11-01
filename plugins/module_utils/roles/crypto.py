import re, json, random
from datetime import timedelta
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from pyparsing import Opt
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
        
        # self._resolve_certs_x509_actions()
        self._set('ret.certs', self._('certs.x509', {}))
    
    def _resolve_certs_x509_actions(self)-> None:
        cfg = self._get_role_cfg()
        certs = self._('certs.x509', {})
        ret = []
        done_ = []

        # for cert_hash in certs.keys():
        #     cert = certs[cert_hash]
            
        #     if not self._requires_chain(cert):
        #         if not self._is_date_adjusted(cert):
        #             Data.set(certs, f'{cert_hash}._is.date_adjusted', True)
                
        #         [ret, done_] = self._resolve_cert_x509_base_actions(cert, ret, done_, is_prepend=True, is_cert=True)
        #         continue
            
        #     [ret, done_] = self._resolve_cert_x509_base_actions(cert, ret, done_, is_prepend=False, is_cert=False)

        #     root = certs[cert['_root']] if self._has_root(cert) else {}
        #     intermediate = certs[cert['_intermediate']] if self._has_intermediate(cert) else {}

        #     if Validate.filled(root):
        #         if not self._is_date_adjusted(root):
        #             Data.set(certs, f'{root['_hash']}._is.date_adjusted', True)
                

            


            # if self._requires_chain(cert):
                

            #     if self._is_date_adjust(cert):
            #         if Validate.filled(root):
            #             # Lock the root date range
            #             if not self._is_date_adjusted(root):
            #                 Data.set(certs, f'{root['_hash']}._is.date_adjusted', True)
                    
            #         if Validate.filled(intermediate):
                        
            

    #     for cert_key, cert_main in enumerate(certs):
            
            
    #         common_name = Data.get(certs[cert_key], '_csr.common_name')

            # adjust_dates = Validate.is_truthy(Helper.first_filled(
            #     Data.get(certs[cert_key], '_auto_adjust_dates'),
            #     cfg.get('x509_auto_adjust_dates')
            # ))
                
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

    #                 if not self._is_validty_resolved(certs[idx]):

    #                     Data.set(certs[idx])
                    
                
    #             if self._exists_cert(certs[idx]):
    #                 cert_info = self._get_cert_info(certs[idx])
                
            
                
                
                # if not cert_exists:
                #     cert_ = Data.all_except(cert, meta=True)
                #     Data.set(cert_, '_meta.mod', 'cert')
                #     self._append('ret.actions', Helper.copy(cert_))
        
        self._set('ret.certs', certs)
        # self._set('ret.actions', Helper.copy(ret))
    
    def _resolve_cert_x509_base_actions(self, cert: Mapping, ret: list, done_: list, **kwargs)-> list:
        is_prepend = kwargs.pop('is_prepend', False)
        is_cert = kwargs.pop('is_cert', False)

        if self._path_private_key(cert) not in done_ and not self._exists_private_key(cert):
            private_key = Data.get(cert, '_private_key')
            Data.set(private_key, '_meta.mod', 'private_key')
            if is_prepend:
                ret.insert(0, Helper.copy(private_key))
            else:
                ret.append(Helper.copy(private_key))
            
            done_.append(self._path_private_key(cert))
        
        if self._path_csr(cert) not in done_ and not self._exists_csr(cert):
            csr = Data.get(cert, '_csr')
            Data.set(csr, '_meta.mod', 'csr')
            if is_prepend:
                ret.insert(0, Helper.copy(csr))
            else:
                ret.append(Helper.copy(csr))

            done_.append(self._path_csr(cert))
        
        if self._requires_chain(cert) and self._path_chain(cert) not in done_ and not self._exists_chain(cert):
            chain = Data.get(cert, '_chain')
            Data.set(chain, '_meta.mod', 'chain')
            Data.set(chain, '_meta.input', self._path_cert(cert))

            if is_prepend:
                ret.insert(0, Helper.copy(chain))
            else:
                ret.append(Helper.copy(chain))

            done_.append(self._path_chain(cert))
        
        if is_cert and self._path_cert(cert) not in done_ and not self._exists_cert(cert):
            cert_ = Data.all_except(cert, meta=True)
            Data.set(cert_, '_meta.mod', 'cert')
            if is_prepend:
                ret.insert(0, Helper.copy(cert_))
            else:
                ret.append(Helper.copy(cert_))

            done_.append(self._path_cert(cert))
        
        return [ret, done_]
    
    def _resolve_certs_x509_hierarchy(self)-> None:
        certs = self._('certs.x509', {})
        for cert_hash, cert in certs.items():
            common_name = Data.get(cert, '_csr.common_name')
            if Validate.blank(common_name):
                raise ValueError('CSR common name cannot be blank for a X509 cert.')
            
            [root, intermediate, intermediate_root] = self._resolve_cert_x509_base_hierarchy(cert, certs)

            if Validate.filled(intermediate):
                Data.append(
                    certs, 
                    f'{cert_hash}._chain.intermediate_certificates', 
                    Data.get(certs, f'{intermediate}.path'), 
                    unique=True
                )
            
            ownca_rel = Helper.first_filled(intermediate, root)
            if Validate.filled(ownca_rel):
                Data.set(
                    certs, 
                    f'{cert_hash}.ownca_path', 
                    Data.get(certs, f'{ownca_rel}.path')
                )
                Data.set(
                    certs, 
                    f'{cert_hash}.ownca_privatekey_path', 
                    Data.get(certs, f'{ownca_rel}.privatekey_path')
                )

            root_rel = Helper.first_filled(root, intermediate_root)
            if Validate.filled(root_rel):
                Data.append(
                    certs, 
                    f'{cert_hash}._chain.root_certificates', 
                    Data.get(certs, f'{root_rel}.path'), 
                    unique=True
                )
            
            if self._is_date_adjust(cert):
                for hash_rel in [root, intermediate_root, intermediate, cert_hash]:
                    if Validate.blank(hash_rel):
                        continue

                    certs = self._adjust_cert_x509_hierarchical_dates(certs[hash_rel], certs)
        
            Data.set(
                certs, 
                f'{cert_hash}._root', 
                root
            )
            Data.set(
                certs, 
                f'{cert_hash}._intermediate', 
                intermediate
            )
            Data.set(
                certs, 
                f'{cert_hash}._intermediate_root', 
                intermediate_root
            )
        
        self._set(f'certs.x509', Helper.copy(certs))
    
    @staticmethod
    def _resolve_cert_x509_parent_hash(cert: Mapping, certs: Mapping, provider: str = 'selfsigned')-> Optional[str]:
        if not Crypto._has_parent(cert):
            return None

        return Data.get(Data.first(
            list(certs.values()),
            lambda entry: Data.get(entry, '_csr.common_name') != Data.get(cert, '_csr.common_name') and Data.get(entry, 'provider') == provider and Data.get(entry, '_csr.common_name') == Data.get(cert, '_parent'),
            default={},
        ), '_hash')
    
    @staticmethod
    def _resolve_cert_x509_root(cert: Mapping, certs: Mapping)-> Optional[str]:
        if Crypto._is_self_signed(cert) or not Crypto._has_parent(cert):
            return None
        
        common_name = Data.get(cert, '_csr.common_name')
        parent_name = Data.get(cert, '_parent')

        return Data.get(Data.first(
            list(certs.values()),
            lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        ), '_hash')
    
    @staticmethod
    def _resolve_cert_x509_intermediate(cert: Mapping, certs: Mapping)-> Optional[str]:
        if Crypto._is_self_signed(cert) or not Crypto._has_parent(cert):
            return None
        
        common_name = Data.get(cert, '_csr.common_name')
        parent_name = Data.get(cert, '_parent')

        return Data.get(Data.first(
            list(certs.values()),
            lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'ownca' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        ), '_hash')
    
    @staticmethod
    def _resolve_cert_x509_base_hierarchy(cert: Mapping, certs: Mapping)-> list:
        root = None
        intermediate = None
        intermediate_root = None

        if Crypto._is_self_signed(cert) or not Crypto._has_parent(cert):
            return [root, intermediate, intermediate_root]
        
        common_name = Data.get(cert, '_csr.common_name')
        parent_name = Data.get(cert, '_parent')

        root = Data.get(Data.first(
            list(certs.values()),
            lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        ), '_hash')
        
        intermediate = Data.get(Data.first(
            list(certs.values()),
            lambda entry: Data.get(entry, '_csr.common_name') != common_name and Data.get(entry, 'provider') == 'ownca' and Data.get(entry, '_csr.common_name') == parent_name,
            default={},
        ), '_hash')

        if Validate.blank(root) and Validate.filled(intermediate) and Validate.filled(Data.get(certs, f'{intermediate}._parent')):
            intermediate_root = Data.get(Data.first(
                list(certs.values()),
                lambda entry: Data.get(entry, '_csr.common_name') not in [common_name, Data.get(intermediate, '_csr.common_name')] and Data.get(entry, 'provider') == 'selfsigned' and Data.get(entry, '_csr.common_name') == Data.get(certs, f'{intermediate}._parent'),
                default={},
            ), '_hash')
        
        return [root, intermediate, intermediate_root]
    
    @staticmethod
    def _adjust_cert_x509_hierarchical_dates(cert: Mapping, certs: Mapping)-> Mapping:
        [root, intermediate, intermediate_root] = Crypto._resolve_cert_x509_base_hierarchy(cert, certs)
        cert_root = certs[root] if Validate.filled(root) else {}
        cert_intermediate = certs[intermediate] if Validate.filled(intermediate) else {}

        if Validate.filled(cert_root):
            if not Crypto._is_date_adjusted(cert_root):
               Helper.dump({'adjust': 'CERT ROOT', 'root': root, 'intermediate': intermediate, 'cert': cert['_hash']})
               Data.set(
                    certs,
                    f'{root}._is.date_adjusted',
                    True
                )
        
            if Validate.filled(cert_intermediate):
                if not Crypto._is_date_adjusted(cert_intermediate):
                    Data.set(
                        certs,
                        f'{intermediate}._was.{Crypto._get_not_key(cert_intermediate, True)}',
                        Crypto._get_not(cert_intermediate, True)
                    )
                    Data.set(
                        certs,
                        f'{intermediate}._was.{Crypto._get_not_key(cert_intermediate, False)}',
                        Crypto._get_not(cert_intermediate, False)
                    )
                    Data.set(
                        certs,
                        f'{intermediate}.{Crypto._get_not_key(cert_intermediate, True)}',
                        Crypto._get_not(cert_root, True) + timedelta(minutes=1)
                    )
                    Data.set(
                        certs,
                        f'{intermediate}.{Crypto._get_not_key(cert_intermediate, False)}',
                        Crypto._get_not(cert_root, False) - timedelta(minutes=1)
                    )
                    Data.set(
                        certs,
                        f'{intermediate}._is.date_adjusted',
                        True
                    )
        
        cert_intermediate = certs[intermediate] if Validate.filled(intermediate) else {}
        if Validate.filled(cert_intermediate) and not Crypto._is_date_adjusted(cert):
            Data.set(
                certs,
                f'{cert['_hash']}._was.{Crypto._get_not_key(cert, True)}',
                Crypto._get_not(cert, True)
            )
            Data.set(
                certs,
                f'{cert['_hash']}._was.{Crypto._get_not_key(cert, False)}',
                Crypto._get_not(cert, False)
            )
            Data.set(
                certs,
                f'{cert['_hash']}.{Crypto._get_not_key(cert, True)}',
                Crypto._get_not(cert_intermediate, True) + timedelta(minutes=1)
            )
            Data.set(
                certs,
                f'{cert['_hash']}.{Crypto._get_not_key(cert, False)}',
                Crypto._get_not(cert_intermediate, False) - timedelta(minutes=1)
            )
            Data.set(
                certs,
                f'{cert['_hash']}._is.date_adjusted',
                True
            )

        return certs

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
        
        if Validate.filled(provider_rev):
            cert = Data.reject(
                cert,
                lambda value, key: str(key).startswith(f'{provider_rev}_')
            )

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
    def _requires_chain(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_chain.root_certificates', []))
    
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
    def _has_parent(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_parent'))
    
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
    def _is_self_signed(cert: Mapping)-> bool:
        return Data.get(cert, 'provider') == 'selfsigned'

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
    
    @staticmethod
    def _get_not_key(cert: Mapping, is_before: bool = True)-> str:
        return f'{Data.get(cert, 'provider', '')}_not_' + ('before' if is_before else 'after')
    
    @staticmethod
    def _get_not(cert: Mapping, is_before: bool = True):
        not_key = Crypto._get_not_key(cert, is_before)
        return Data.get(cert, not_key)
    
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