import re, json, random
from datetime import timedelta
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Fluent
from ansible_collections.aybarsm.all.plugins.module_utils._crypto.helper import CryptoHelper as chelper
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
        
        files_found = self._find_files(True)
        certs = {}
        for cert in (self._resolve_certs_x509_auto() + cfg.get('x509_certs', [])):
            cert = chelper.x509_resolve_cert(cert, cfg, files_found)
            certs[cert['_hash']] = Helper.copy(cert)
        
        certs = chelper.x509_resolve_hierarchy(certs)

        # self._resolve_certs_x509_hierarchy()
        
        # self._resolve_certs_x509_actions()
        # self._set('ret.certs', self._('certs.x509', {}))
        self._set('ret.certs', certs)
    
    
    def _resolve_cert_x509_base_actions(self, cert: Mapping, ret: list, done_: list, **kwargs)-> list:
        is_prepend = kwargs.pop('is_prepend', False)
        is_cert = kwargs.pop('is_cert', False)

        if chelper.get_private_key_path(cert) not in done_ and not chelper.private_key_exists(cert):
            private_key = Data.get(cert, '_private_key')
            Data.set(private_key, '_meta.mod', 'private_key')
            if is_prepend:
                ret.insert(0, Helper.copy(private_key))
            else:
                ret.append(Helper.copy(private_key))
            
            done_.append(chelper.get_private_key_path(cert))
        
        if chelper.get_csr_path(cert) not in done_ and not chelper.csr_exists(cert):
            csr = Data.get(cert, '_csr')
            Data.set(csr, '_meta.mod', 'csr')
            if is_prepend:
                ret.insert(0, Helper.copy(csr))
            else:
                ret.append(Helper.copy(csr))

            done_.append(chelper.get_csr_path(cert))
        
        if chelper.chain_required(cert) and chelper.get_chain_path(cert) not in done_ and not chelper.chain_exists(cert):
            chain = Data.get(cert, '_chain')
            Data.set(chain, '_meta.mod', 'chain')
            Data.set(chain, '_meta.input', chelper.get_cert_path(cert))

            if is_prepend:
                ret.insert(0, Helper.copy(chain))
            else:
                ret.append(Helper.copy(chain))

            done_.append(chelper.get_chain_path(cert))
        
        if is_cert and chelper.get_cert_path(cert) not in done_ and not chelper.cert_exists(cert):
            cert_ = Data.all_except(cert, meta=True)
            Data.set(cert_, '_meta.mod', 'cert')
            if is_prepend:
                ret.insert(0, Helper.copy(cert_))
            else:
                ret.append(Helper.copy(cert_))

            done_.append(chelper.get_cert_path(cert))
        
        return [ret, done_]
    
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