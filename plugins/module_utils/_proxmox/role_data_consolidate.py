import re
from typing import Mapping, Iterable, Literal
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox as RoleProxmox
from ansible_collections.aybarsm.all.plugins.module_utils.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class RoleDataConsolidate:
    def __init__(self, role: RoleProxmox):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_validate import HostDataValidate
        self.role: RoleProxmox = role
        # self.validation: HostDataValidate = HostDataValidate(self.role)

    def run(self):
        task_ = self.role._conf('tasks.result_role_data')
        self.role.set_cache(Fluent(self.role.vars(task_, {})))
    
        for host in self.role.play_batch():
            self._resolve_host_data(host)
            # self.validation.run(host)
            
            if self.role._is(host, 'pve'):
                self._resolve_pve_deployment(host)

        self._resolve_pve_clusters()
        self.role._set('ret', self.role.cache.all())
    
    def _resolve_host_data(self, host: str)-> None:
        task_ = self.role._conf('tasks.result_host_data')
        host_vars_ = self.role.host_vars(host, task_, {})
        self.role.cache.set(f'hosts.{host}', host_vars_)

    def _resolve_pve_deployment(self, host: str)-> None:
        self._resolve_pve_certs(host)
    
    def _resolve_pve_certs(self, host: str)-> None:
        if not self.role._has(host, 'pve.cert.actions'):
            return
        
        fingerprints = list(self.role._get_host_pve(host, 'cert.fingerprints', {}).values())
        if Validate.blank(fingerprints):
            return
        
        fingerprints = Data.map(fingerprints, lambda entry: str(entry).lower())
        not_before = self.role._get_host_pve(host, 'cert.not_before')
        not_after = self.role._get_host_pve(host, 'cert.not_after')
        certs = self.role._get_host_pve(host, 'info.certs', [])
        cert = Data.first(
            certs, 
            lambda entry: self._is_cert_match(entry, fingerprints, not_before, not_after),
            default = {}
        )

        if Validate.filled(cert):
            return
        
        cert_chain = self.role._get_host_cfg(host, 'pve_certificate_chain')
        cert_key = self.role._get_host_cfg(host, 'pve_certificate_key')

        if self.role._has(host, 'pve.cert.key_pass'):
            cert_key_pass = self.role._get_host_cfg(host, 'pve_certificate_key_passphrase')
            cert_key = self._get_unlocked_cert_key(host, cert_key, cert_key_pass)
        
        kwargs = self._to_pve_cert_action(cert_chain, cert_key)

        self.role.cache.append(
            f'hosts.{host}.actions',
            self.role.to_module_action('aybarsm.utils.pve_sh', host, **kwargs)
        )
    
    def _resolve_pve_clusters(self)-> None:
        if not self.role._is_play_deployment() and not self.role.tag_eligible('debug'):
            return
        
        clusters = self.role._get_pve_clusters()
        if Validate.blank(clusters):
            return
        
        for name_ in clusters:
            for member in self.role._get_pve_cluster(name_, 'hosts', []):
                self._resolve_pve_cluster_member(name_, member)

            self._resolve_pve_cluster_ssh_config(name_)
            self._resolve_pve_cluster_sshd_config(name_)
            self._resolve_pve_cluster_access(name_)
            
    def _resolve_pve_cluster_member(self, name_: str, member: str)-> None:
        initatitor = self.role._get_pve_cluster(name_, 'initatitor', '')
        member_fqdn = self.role._get_node(member, 'fqdn')
        member_ssh_port = str(self.role._get_node(member, 'ssh_port'))
        member_host_key = self.role._get_node(member, 'host_key')
        member_pub_key = self.role._get_node(member, 'pub_key')
        member_hosts_all = self.role._get_node(member, 'hosts_all')

        self.role.cache.append(
            f'pve.clusters.{name_}.ssh.auth_keys', 
            self._to_authorized_key_action(member_fqdn, member_pub_key)
        )
        
        self.role.cache.append(
            f'pve.clusters.{name_}.ssh.known_hosts', 
            Data.map(
                member_hosts_all,
                lambda entry: self._to_known_hosts_action(entry, member_host_key)
            ),
            extend=True,
        )

        self.role.cache.append(
            f'pve.clusters.{name_}.ssh.ports.{member_ssh_port}', 
            member_hosts_all,
            unique=True,
            extend=True,
        )

        if member != initatitor and self.role._is(member, 'pve_cluster_missing'):
            self._resolve_pve_cluster_member_initialisation(name_, member)

    def _resolve_pve_cluster_member_initialisation(self, name_: str, member: str)-> None:
        initatitor = self.role._get_pve_cluster(name_, 'initatitor', '')
        kwargs = Data.pick(
            self.role._get_host_pve_cluster(member, '', {}),
            'link_primary', 'links', 'link_priorities', 'nodeid', 'votes',
        )

        kwargs['name'] = self.role._get_node(initatitor, 'hostname') #type: ignore
        kwargs['method'] = 'add' #type: ignore
        kwargs = self.role._to_pve_cm_cluster_action(**kwargs) #type: ignore

        self.role.cache.append(
            f'hosts.{member}.actions',
            self.role.to_module_action('aybarsm.utils.pve_cm', member, **kwargs)
        )
        self.role.cache.set(
            f'hosts.{member}.is.pve_cluster_add',
            True
        )
        self.role.cache.set(
            f'hosts.{initatitor}.is.pve_cluster_add',
            True
        )
    
    def _resolve_pve_cluster_ssh_config(self, name_: str)-> None:
        ssh_ports = self.role.cache.get(f'pve.clusters.{name_}.ssh.ports', {})
        content = []

        for ssh_port, ssh_hosts in ssh_ports.items():
            ssh_hosts.sort()
            content.append(f'Host {' '.join(ssh_hosts)}')
            content.append(Str.pad_left(f'Port {ssh_port}', dent=True))
            content.append(Str.pad_left('User root', dent=True))
            content.append(Str.pad_left('IdentityFile /root/.ssh/id_ed25519', dent=True))
        
        self.role.cache.set(
            f'pve.clusters.{name_}.ssh.config.content', 
            content
        )
    
    def _resolve_pve_cluster_sshd_config(self, name_: str)-> None:
        self.role.cache.append(
            f'pve.clusters.{name_}.sshd.config.content',
            [
                f'Match Address {','.join(self.role._get_pve_cluster(name_, 'links', []))}',
                Str.pad_left('PermitRootLogin prohibit-password', dent=True),
                'Match all',
            ],
            extend = True
        )
    
    def _resolve_pve_cluster_access(self, name_: str)-> None:
        initatitor = self.role._get_pve_cluster(name_, 'initatitor', '')
        cluster_access = Data.only_with(
            self.role._get_host_cfg(initatitor, 'pve_cluster', {}),
            'domains', 'roles', 'groups', 'users', 'acl'
        )
        
        for type_, entries in cluster_access.items(): #type: ignore
            for entry in entries:
                method = 'set' if type_ == 'acl' else 'create'
                kwargs = self._to_pve_cluster_access_action(type_, method, entry)
                self.role.cache.append(
                    f'hosts.{initatitor}.actions',
                    self.role.to_module_action('aybarsm.utils.pve_sh', initatitor, **kwargs)
                )

        return
        
    
    def _get_unlocked_cert_key(self, host: str, cert_key: str, cert_key_pass: str)-> str:
        kwargs = {
            'module_name': 'community.crypto.openssl_privatekey_convert',
            'module_args': {
                'dest_path': Helper.path_tmp(f'proxmox_temp_pve_{host}_cert.key.pem'),
                'format': 'pkcs1',
                'src_content': cert_key,
                'src_passphrase': cert_key_pass,
                'mode': '0600',
                'owner': Helper.get_uname(),
                'group': Helper.get_gname(),
            }
        }

        module_result = self.role._exec_module(**kwargs)
        if Validate.truthy(Data.get(module_result, 'failed')):
            raise RuntimeError(f'Failed to unlock certificate private key: {Data.get(module_result, 'msg', '')}')

        cert_key_unlocked = Helper.fs_get(module_result['invocation']['module_args']['dest_path'])
        cert_key_unlocked = cert_key_unlocked.strip()
        Helper.fs_delete(module_result['invocation']['module_args']['dest_path'])
        return cert_key_unlocked
        
    @staticmethod
    def _to_pve_cert_action(cert_chain: str, cert_key: str)-> dict:
        return {
            '_meta': {
                'segment': 'pve::deploy',
                'purpose': 'certificate',
            },
            '_module': {
                'no_log': True,
            },
            'method': 'create',
            'endpoint': 'nodes/{node}/certificates/custom',
            'args': [
                f'certificates "{cert_chain}"',
                f'key "{cert_key}"',
                'restart 1'
            ]
        }

    @staticmethod
    def _to_known_hosts_action(name: str, host_key: str)-> dict:
        return {
            '_meta': {
                'segment': 'pve::cluster::deploy',
                'purpose': 'known_hosts',
            },
            'key': f'{name} ssh-ed25519 {host_key}',
            'name': name,
            'state': 'present',
            'hash_host': True
        }
    
    @staticmethod
    def _to_authorized_key_action(fqdn: str, pub_key: str)-> dict:
        return {
            '_meta': {
                'segment': 'pve::cluster::deploy',
                'purpose': 'authorized_key',
            },
            'comment': f'root@{fqdn}',
            'key': f'ssh-ed25519 {pub_key}',
            'user': 'root',
            'follow': True,
            'state': 'present',
        }
    
    @staticmethod
    def _to_pve_cluster_access_action(
        type_: Literal['domains', 'groups', 'roles', 'users', 'acl'],
        method: Literal['create', 'set', 'delete'],
        entry: Mapping,
        identifier: str = '',
    )-> dict:
        packed = []
        if method in ['create', 'set']:
            if type_ in ['users', 'acl']:
                packed = ['groups']
            
            if type_ == 'acl':
                packed.append('roles')
            
        return {
            '_meta': {
                'segment': 'pve::cluster::configure',
                'purpose': f'access::{type_}',
            },
            '_module': {
                'no_log': True,
            },
            'method': method,
            'endpoint': f'access/{type_}' + (f'/{identifier}' if method != 'create' and Validate.filled(identifier) else ''),
            'args': Proxmox.command_flatten_args(Data.all_except(entry, meta=True), packed=packed) #type: ignore
        }
    
    @staticmethod
    def _is_cert_match(entry: Mapping, fingerprints: Iterable[str], not_before: int, not_after: int)-> bool:
        return Data.filled(entry, 'fingerprint') and Data.filled(entry, 'notbefore') and Data.filled(entry, 'notafter') and str(entry['fingerprint']).lower() in fingerprints and entry['notbefore'] == not_before and entry['notafter'] == not_after


    @staticmethod
    def _is_cluster_known_host(entry: Mapping, cluster_hosts_all: Iterable[str])-> bool:
        return Data.filled(entry, 'hmac_key') and Data.filled(entry, 'hash') and Validate.is_host_matches_host_hash(entry['hmac_key'], entry['hash'], *cluster_hosts_all)

    