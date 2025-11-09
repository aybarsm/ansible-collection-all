import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class RoleDataConsolidate:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        self.role.set_cache(Fluent(self.role.vars('proxmox__data.result', {})))
        
        for host in self.role.play_batch():
            self._resolve_host_data(host)
            
            is_pve = self.role._is(host, 'pve')
            is_deploy_tagged = self.role._run_tag('pve.deploy')
            is_deploy_cluster_tagged = self.role._run_tag('pve.cluster.deploy')
            
            if is_pve and (is_deploy_tagged or is_deploy_cluster_tagged):
                self._resolve_pve_deployment(host)

            # self._resolve_pve_deployment(host)
            # self._resolve_pve_cluster_preparations(host)

        # self._resolve_pve_clusters()
        self.role._set('ret', self.role.cache.all())
    
    def _resolve_host_data(self, host: str)-> None:
        self.role.cache.set(f'hosts.{host}', self.role.host_vars(host=host, key='proxmox__host_data.result', default={}))

    def _resolve_pve_deployment(self, host: str)-> None:
        self._resolve_pve_certs(host)
    
    def _resolve_pve_certs(self, host: str)-> None:
        if not self.role._has(host, 'pve.cert.actions'):
            return
        
        fingerprints = list(self.role._get_pve(host, 'cert.fingerprints', {}).values())
        if Validate.blank(fingerprints):
            return
        
        fingerprints = Data.map(fingerprints, lambda entry: str(entry).lower())
        not_before = self.role._get_pve(host, 'cert.not_before')
        not_after = self.role._get_pve(host, 'cert.not_after')
        certs = self.role._get_pve(host, 'info.certs', [])
        cert = Data.first(
            certs, 
            lambda entry: str(entry['fingerprint']).lower() in fingerprints and entry['notbefore'] == not_before and entry['notafter'] == not_after,
            default = {}
        )

        if Validate.filled(cert):
            return
        
        cert_chain = self.role._get_cfg(host, 'pve_certificate_chain')
        cert_key = self.role._get_cfg(host, 'pve_certificate_key')

        if self.role._has(host, 'pve.cert.key_pass'):
            cert_key_pass = self.role._get_cfg(host, 'pve_certificate_key_passphrase')
            cert_key = self._get_unlocked_cert_key(host, cert_key, cert_key_pass)
        
        kwargs = self.to_pve_cert_action(cert_chain, cert_key)

        self.role.cache.append(
            f'hosts.{host}.actions',
            self.role.to_module_action('aybarsm.utils.pve_sh', host, **kwargs)
        )
    
    # def _resolve_pve_deployment(self, host: str)-> None:
    #     self._resolve_pve_cert_actions(host)

    # def _resolve_pve_cert_actions(self, host: str)-> None:
    #     if not self.role._has(host, 'pve.cert.actions'):
    #         return
        
    #     fingerprints = list(self.role._get_pve(host, 'cert.fingerprints', {}).values())
    #     if Validate.blank(fingerprints):
    #         return
        
    #     fingerprints = Data.map(fingerprints, lambda entry: str(entry).lower())
    #     not_before = self.role._get_pve(host, 'cert.not_before')
    #     not_after = self.role._get_pve(host, 'cert.not_after')
    #     certs = self.role._get_pve(host, 'info.certs', [])
    #     cert = Data.first(
    #         certs, 
    #         lambda entry: str(entry['fingerprint']).lower() in fingerprints and entry['notbefore'] == not_before and entry['notafter'] == not_after,
    #         default = {}
    #     )

    #     if Validate.blank(cert):
    #         action_kwargs = {
    #             '_meta': {
    #                 'segment': 'pve::deploy',
    #                 'priority': 25,
    #             },
    #             '_module': {
    #                 'no_log': True,
    #             },
    #             'method': 'create',
    #             'endpoint': 'nodes/{node}/certificates/custom',
    #             'args': [
    #                 f'certificates "{self.role._get_cfg(host, 'pve_certificate_chain')}"',
    #                 'restart 1'
    #             ]
    #         }

    #         cert_key = self.role._get_cfg(host, 'pve_certificate_key')

    #         if self.role._has(host, 'pve.cert.key_pass'):
    #             module_kwargs = {
    #                 'module_name': 'community.crypto.openssl_privatekey_convert',
    #                 'module_args': {
    #                     'dest_path': Helper.path_tmp(f'proxmox_temp_pve_{host}_cert.key.pem'),
    #                     'format': 'pkcs1',
    #                     'src_content': cert_key,
    #                     'src_passphrase': self.role._get_cfg(host, 'pve_certificate_key_passphrase'),
    #                     'mode': '0600',
    #                     'owner': Helper.get_uname(),
    #                     'group': Helper.get_gname(),
    #                 }
    #             }

    #             module_result = self.role._exec_module(**module_kwargs)
    #             cert_key_unlocked = Helper.fs_get(module_result['invocation']['module_args']['dest_path'])
    #             cert_key_unlocked = cert_key_unlocked.strip()
    #             Helper.fs_delete(module_result['invocation']['module_args']['dest_path'])
    #             action_kwargs['args'].append(f'key "{cert_key_unlocked}"')
    #         else:
    #             action_kwargs['args'].append(f'key "{cert_key}"')

    #         self.role.cache.append(
    #             f'hosts.{host}.actions',
    #             self.role.to_module_action('aybarsm.utils.pve_sh', host, **action_kwargs)
    #         )
    
    # def _resolve_pve_cluster_preparations(self, host: str)-> None:
    #     is_pve_cluster = self.role._is(host, 'pve_cluster')
    #     is_deploy_tagged = self.role._run_tag('pve.cluster.deploy')
    #     if not is_pve_cluster or not is_deploy_tagged:
    #         return
        
    #     pub_key_exists = Validate.truthy(self.role.host_vars(host, 'proxmox__stat_cluster_root_user_ssh_public_key.stat.exists'))
    #     if pub_key_exists:
    #         pub_key = str(self.role.host_vars(host, 'proxmox__get_cluster_root_user_ssh_public_key.content')).strip()
    #         pub_key = Helper.b64_decode(pub_key).strip()
    #     else:
    #         pub_key = self.role.host_vars(host, 'proxmox__exec_cluster_root_user.ssh_public_key')
    
    #     if Validate.filled(pub_key):
    #         pub_key = re.sub(r'\\s+', ' ', pub_key)
    #         pub_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', pub_key)
    #         if pub_key:
    #             pub_key = str(pub_key.group(1)).strip()
        
    #         self.role.cache.set(f'hosts.{host}.node.pub_key', pub_key)

    #     host_key = str(self.role.host_vars(host, 'proxmox__get_cluster_host_key_file.content')).strip()
    #     if Validate.filled(host_key):
    #         host_key = Helper.b64_decode(host_key).strip()
    #         host_key = re.sub(r'\\s+', ' ', host_key)
    #         host_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', host_key)
    #         if host_key:
    #             host_key = str(host_key.group(1)).strip()
        
    #         self.role.cache.set(f'hosts.{host}.node.host_key', host_key)
        
    #     hosts_file_raw = str(self.role.host_vars(host, 'proxmox__get_cluster_hosts_file.content')).strip()
    #     if Validate.filled(hosts_file_raw):
    #         hosts_file_raw = Helper.b64_decode(hosts_file_raw).strip()
    #         hosts_file_raw = list(Data.get(self.role._lookup(
    #             'aybarsm.all.role_network',
    #             op='parse_hosts_file',
    #             config={'content': hosts_file_raw},
    #             flat_ret=True
    #         ), 'result', []))

    #         cluster_name = self.role._get_pve(host, 'cluster.name')
    #         cluster_links = self.role._get_pve_cluster(cluster_name, 'links')
    #         cluster_hostnames = self.role._get_pve_cluster(cluster_name, 'hostnames')
    #         cluster_fqdns = self.role._get_pve_cluster(cluster_name, 'fqdns')
    #         cluster_host_entries = cluster_hostnames + cluster_fqdns
    #         markers = [
    #             self.role._CONF['markers']['pve']['cluster']['hosts_file_adjusted'],
    #             self.role._CONF['markers']['pve']['cluster']['hosts_file_cluster'],
    #         ]
            
    #         reject = []
    #         temp_blank_raw = []
    #         hosts_file = []
    #         for idx, entry in enumerate(hosts_file_raw):
    #             if idx in reject:
    #                 continue
                
    #             if 'raw' in entry:
    #                 raw = str(entry['raw']).strip()
    #                 is_begin_blank = Validate.blank(hosts_file) and Validate.blank(raw)
    #                 is_marker_line = raw.startswith('#') and Validate.str_endswith(raw, *markers)
                    
    #                 if is_marker_line:
    #                     self.role.cache.increase(f'hosts.{host}._meta.node.markers.hosts_file')
                        
    #                     is_prev_raw = len(hosts_file) > 0 and 'raw' in hosts_file[-1]
    #                     if is_prev_raw and str(hosts_file[-1]['raw']).strip() == '#':
    #                         hosts_file.pop()
                        
    #                     is_next_raw = Data.has(hosts_file_raw, idx+1) and 'raw' in hosts_file_raw[idx+1]
    #                     if is_next_raw and str(hosts_file_raw[idx+1]['raw']).strip() == '#':
    #                         reject.append(idx+1)


    #                 if is_begin_blank or is_marker_line:
    #                     continue
                    
    #                 if Validate.blank(raw):
    #                     temp_blank_raw.append(entry)
    #                     continue
                
    #             if entry.get('ip') in cluster_links or Validate.contains(cluster_host_entries, *[entry.get('hostname'), entry.get('fqdn')]):
    #                 continue

    #             if Validate.filled(temp_blank_raw):
    #                 hosts_file.extend(temp_blank_raw)
    #                 temp_blank_raw = []
                
    #             hosts_file.append(entry)
            
    #         self.role.cache.set(f'hosts.{host}.node.hosts_file', hosts_file)
    
    def _resolve_pve_clusters(self)-> None:
        is_deploy_tagged = self.role._run_tag('pve.cluster.deploy')
        if not is_deploy_tagged:
            return
    
        play_hash = self.role._play_hash()
        for name_, cfg in self.role._get_pve_clusters().items():
            cluster_links = Data.get(cfg, 'links')
            cluster_hostnames = Data.get(cfg, 'hostnames')
            cluster_fqdns = Data.get(cfg, 'fqdns')

            ssh_config_content = []
            ssh_ports = {}
            auth_keys = []
            known_hosts = []

            for member in Data.get(cfg, 'hosts', []):
                member_fqdn = self.role._get_node_fqdn(member)
                member_hostname = self.role._get_node_hostname(member)
                member_cluster_links = self.role._get_pve_cluster_links(member)
                member_ssh_port = str(self.role._get_node_ssh_port(member))
                member_pub_key = self.role._get_node(member, 'pub_key')
                member_host_key = self.role._get_node(member, 'host_key')
                member_hosts_file = self.role._get_node(member, 'hosts_file')
                

                member_ssh_hosts = [member_fqdn, member_hostname] + member_cluster_links

                auth_keys.append(self.to_auth_key_entry(play_hash, member, member_fqdn, member_pub_key))
                known_hosts.extend(self.to_known_host_entries(play_hash, member, member_host_key, *([member_fqdn, member_hostname] + member_cluster_links)))

                Data.append(ssh_ports, member_ssh_port, member_ssh_hosts, unique=True, extend=True)
                # self.role.cache.set(f'hosts.{member}.node.hosts_file', member_cluster_hosts_file)
            
            for ssh_port, ssh_hosts in ssh_ports.items():
                ssh_hosts.sort()
                ssh_config_content.append(f'Host {' '.join(ssh_hosts)}')
                ssh_config_content.append(Str.pad_left(f'Port {ssh_port}', dent=True))
                ssh_config_content.append(Str.pad_left('User root', dent=True))
                ssh_config_content.append(Str.pad_left('IdentityFile /root/.ssh/id_ed25519', dent=True))

            self.role.cache.set(f'pve.clusters.{name_}.ssh.auth_keys', Helper.copy(auth_keys))
            self.role.cache.set(f'pve.clusters.{name_}.ssh.known_hosts', Helper.copy(known_hosts))
            self.role.cache.set(f'pve.clusters.{name_}.ssh.config.content', Helper.copy(ssh_config_content))
            self.role.cache.append(
                f'pve.clusters.{name_}.sshd.config.content',
                [
                    # f'Match Address {','.join(cluster_links)} Host {','.join(cluster_host_entries)}',
                    f'Match Address {','.join(cluster_links)}',
                    Str.pad_left('PermitRootLogin prohibit-password', dent=True),
                    'Match all',
                ],
                extend = True
            )
    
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
    def to_pve_cert_action(cert_chain: str, cert_key: str)-> dict:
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
    def to_auth_key_entry(play_hash: str, host: str, fqdn: str, pub_key: str)-> dict:
        return {
            '_meta': {
                'hash': play_hash,
                'module': 'ansible.posix.authorized_key',
                'host': host,
            },
            '_module': {
                'become': True,
            },
            'comment': f'root@{fqdn}',
            'key': f'ssh-ed25519 {pub_key}',
            'user': 'root',
            'follow': True,
            'state': 'present',
        }

    @staticmethod
    def to_known_host_entries(play_hash: str, host: str, host_key: str, *args)-> list:
        ret = []
        args = Data.where(list(set(args)), lambda entry: Validate.filled(entry), default=[])
        
        for name_ in args:
            ret.append({
                '_meta': {
                    'hash': play_hash,
                    'module': 'ansible.builtin.known_hosts',
                    'host': host,
                },
                '_module': {
                    'become': True,
                },
                'key': f'{name_} ssh-ed25519 {host_key}',
                'name': name_,
                'state': 'present',
                'hash_host': True
            })
        
        return ret
    
    @staticmethod
    def to_member_cluster_hosts_file(
        member_hosts_file: list, 
        cluster_host_entries: list, 
        cluster_links: list
    )-> list:
        reject = []
        ret = []

        for entry in member_hosts_file:
            if Validate.blank(ret) and 'raw' in entry and Validate.blank(entry['raw']):
                continue
            
            if entry.get('ip') in cluster_links or entry.get('hostname') in cluster_host_entries or entry.get('fqdn') in cluster_host_entries:
                continue

            ret.append(entry)
        
        ret.reverse()

        for idx, entry in enumerate(ret):
            if 'raw' in entry and Validate.blank(entry['raw']):
                reject.append(idx)
            else:
                break
        
        reject.sort(reverse=True)

        
        ret.reverse()

        return []