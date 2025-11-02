import re, json, random
from datetime import timedelta
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Fluent
from ansible_collections.aybarsm.all.plugins.module_utils._crypto.helper import CryptoHelper

class Crypto(RoleManager):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        self._meta_set('role.name', 'crypto')
        
    def get_result(self, module = None):
        self._module = module

        op_name = self.op('')
        if Validate.has_method(self, op_name):
            getattr(self, op_name)()

        return self._('ret', {})
    
    def facts_x509(self)-> None:
        cfg = self.get_role_cfg()
        
        self._validate_data_path()
        
        ts = Helper.ts()
        files_found = self._find_files(True)
        certs = {}
        for cert in (self._resolve_certs_x509_auto() + cfg.get('x509_certs', [])):
            cert = CryptoHelper.x509_resolve_cert(cert, cfg, files_found, self._module, self.vars())
            certs[cert['_hash']] = Helper.copy(cert)
        
        certs = CryptoHelper.x509_resolve_hierarchy(certs)
        certs = CryptoHelper.x509_prepare_certs(certs)
        # FIXME: Remove Shuffle
        certs = dict(random.sample(list(certs.items()), len(certs)))

        actions = {}
        done_ = []
        for cert in certs.values():
            # root = CryptoHelper.get_x509_root(cert, certs)
            # intermediate = CryptoHelper.get_x509_intermediate(cert, certs)
            # intermediate_root = CryptoHelper.get_x509_root(intermediate, certs) if Validate.filled(intermediate) else {}
            # for parent in [intermediate, intermediate_root, root]:
            #     if Validate.blank(parent):
            #         continue

            #     [actions, done_] = self._resolve_cert_x509_base_actions(parent, actions, done_, is_prepend=True)

            [actions, done_] = self._resolve_cert_x509_base_actions(cert, actions, done_)
        
        self._set('ret.actions', Helper.copy(actions))
        # self._set('ret.certs', Helper.copy(certs))
    
    def _resolve_cert_x509_base_actions(self, cert: Mapping, actions: Mapping, done_: list, **kwargs)-> list:
        is_prepend = kwargs.pop('is_prepend', False)

        if CryptoHelper.get_private_key_path(cert) not in done_ and not CryptoHelper.private_key_exists(cert):
            private_key = Data.get(cert, '_private_key')
            if Validate.is_item_exec(private_key):
                Data.set(private_key, '_priority', Data.get(cert, '_priority.private_key'))
                Data.append(actions, 'private_key', Helper.copy(private_key))
                # if is_prepend:
                #     Data.prepend(actions, 'private_key', Helper.copy(private_key))
                # else:
                #     Data.append(actions, 'private_key', Helper.copy(private_key))
            
            done_.append(CryptoHelper.get_private_key_path(cert))
        
        if CryptoHelper.get_csr_path(cert) not in done_ and not CryptoHelper.csr_exists(cert):
            csr = Data.get(cert, '_csr')
            if Validate.is_item_exec(csr):
                Data.set(csr, '_priority', Data.get(cert, '_priority.csr'))
                Data.append(actions, 'csr', Helper.copy(csr))
                # if is_prepend:
                #     Data.prepend(actions, 'csr', Helper.copy(csr))
                # else:
                #     Data.append(actions, 'csr', Helper.copy(csr))

            done_.append(CryptoHelper.get_csr_path(cert))
        
        if CryptoHelper.chain_required(cert) and CryptoHelper.get_chain_path(cert) not in done_ and not CryptoHelper.chain_exists(cert):
            chain = Data.get(cert, '_chain')
            if Validate.is_item_exec(chain):
                Data.set(chain, '_meta.input', CryptoHelper.get_cert_path(cert))
                Data.set(chain, '_priority', Data.get(cert, '_priority.chain'))
                Data.append(actions, 'chain', Helper.copy(chain))
                # if is_prepend:
                #     Data.prepend(actions, 'chain', Helper.copy(chain))
                # else:
                #     Data.append(actions, 'chain', Helper.copy(chain))

            done_.append(CryptoHelper.get_chain_path(cert))
        
        if CryptoHelper.get_cert_path(cert) not in done_ and (not CryptoHelper.cert_exists(cert) or CryptoHelper.is_renewal(cert)):
            cert_ = Data.all_except(cert, meta=True)
            if Validate.is_item_exec(cert_):
                Data.set(cert_, '_priority', Data.get(cert, '_priority.cert'))
                Data.append(actions, 'cert', Helper.copy(cert_))
                # if is_prepend:
                #     Data.prepend(actions, 'cert', Helper.copy(cert_))
                # else:
                #     Data.append(actions, 'cert', Helper.copy(cert_))

            done_.append(CryptoHelper.get_cert_path(cert))
        
        return [actions, done_]
    
    def _resolve_certs_x509_auto(self)-> list:
        cfg = self.get_role_cfg()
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
    
    def _get_cert_info(self, cert: Mapping):
        return self._module._execute_module( #type: ignore
            module_name = 'community.crypto.x509_certificate_info',
            module_args = {
                'path': CryptoHelper.get_cert_path(cert),
            },
            task_vars = self.vars()
        )

    def _get_data_path(self, x509: bool = True)-> str:
        cfg = self.get_role_cfg()
        return cfg.get('x509_path_data', '') if x509 else cfg.get('acme_path_data', '')

    def _validate_data_path(self, x509: bool = True):
        cfg = self.get_role_cfg()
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
        cfg = self.get_role_cfg()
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
        
        if op == 'facts_x509':
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret