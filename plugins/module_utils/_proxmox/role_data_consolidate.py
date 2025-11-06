import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class RoleDataConsolidate:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        self.role.set_cache(Fluent(self.role.vars('proxmox__data.result', {})))
        # cache_path = self.role.cache.get('play.cache_file')
        # self.role.cache.on_save = lambda data: Helper.json_save(data, cache_path, overwrite=True)
        # self.role._meta_set('conf.cache.loaded', True)
        
        for host in self.role.play_batch():
            self._combine_host_data(host)
        #     self._resolve_pve_cluster_preparations(host)

        # self._resolve_pve_clusters()
        self.role._set('ret', Helper.copy(self.role.cache.all()))
    
    def _combine_host_data(self, host: str)-> None:
        host_cache = self.role.cache.get(f'hosts.{host}', {})
        host_data = self.role.host_vars(host=host, key='proxmox__host.result', default={})
        self.role.cache.set(
            f'hosts.{host}',
            Data.combine(host_data, host_cache, recursive=True, list_merge='prepend_rp')
        )
    
    def _resolve_pve_cluster_preparations(self, host: str)-> None:
        if not self.role._is(host, 'pve_cluster'):
            return
        
        pub_key = self.role.host_vars(host, 'proxmox__exec_cluster_user_pam_root.ssh_public_key')
        if Validate.filled(pub_key):
            pub_key = re.sub(r'\\s+', ' ', pub_key)
            pub_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', pub_key)
            if pub_key:
                pub_key = str(pub_key.group(1)).strip()
        
            self.role._set('ret.node.pub_key', pub_key)

        host_key = self.role.host_vars(host, 'proxmox__get_cluster_node_host_key_file.content')
        if Validate.filled(host_key):
            host_key = Helper.b64_decode(str(host_key).strip()).strip()
            host_key = re.sub(r'\\s+', ' ', host_key)
            host_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', host_key)
            if host_key:
                host_key = str(host_key.group(1)).strip()
        
            self.role._set('ret.node.host_key', host_key)
        
        hosts_file = self.role.host_vars(host, 'proxmox__get_cluster_node_hosts_file.content')
        if Validate.filled(hosts_file):
            hosts_file = Helper.b64_decode(str(hosts_file).strip()).strip()
            hosts_file = self.role._lookup(
                'aybarsm.all.role_network',
                op='parse_hosts_file',
                config={'content': hosts_file}
            )

            self.role._set('ret.node.hosts_file', hosts_file)
    
    def _resolve_pve_clusters(self)-> None:
        for name_, cfg in self.role._get_pve_clusters().items():
            ssh_config_content = []
            ssh_ports = {}

            for host in Data.get(cfg, 'hosts', []):
                host_ssh_port = str(self.role._get_node_ssh_port(host))
                host_ssh_hosts = [self.role._get_node_fqdn(host), self.role._get_node_hostname(host)]
                host_ssh_hosts.extend(self.role._get_pve_cluster_links(host))
                Data.append(ssh_ports, host_ssh_port, host_ssh_hosts, unique=True, extend=True)
            
            for ssh_port, ssh_hosts in ssh_ports.items():
                ssh_hosts.sort()
                ssh_config_content.append(f'Host {' '.join(ssh_hosts)}')
                ssh_config_content.append(Str.pad_left(f'Port {ssh_port}', dent=True))
                ssh_config_content.append(Str.pad_left('User root', dent=True))
                ssh_config_content.append(Str.pad_left('IdentityFile /root/.ssh/id_ed25519', dent=True))

            self.role.cache.set(f'pve.clusters.{name_}.ssh.config.content', Helper.copy(ssh_config_content))
    
    # def _actions_host_pve_cluster(self, host: str)-> None:
    #     if not self._is(host, 'pve_cluster'):
    #         return

    #     play_hash = self._play_hash()
    #     cluster_hosts = self.cache.get(f"hosts.{host}.pve.cluster.hosts", [])
    #     for member in cluster_hosts:
    #         self._resolve_host_preparations(member)
    #         member_fqdn = self.cache.get(f"hosts.{member}.node.fqdn", [])
    #         member_pub_key = self.cache.get(f'hosts.{member}.node.pub_key')
    #         member_host_key = self.cache.get(f'hosts.{member}.node.host_key')
            
    #         if Validate.filled(member_pub_key):
    #             self._append('ret.actions', {
    #                 '_meta': {
    #                     'hash': play_hash,
    #                     'module': 'ansible.posix.authorized_key',
    #                     'host': host,
    #                 },
    #                 '_module': {
    #                     'become': True,
    #                 },
    #                 'comment': f'root@{member_fqdn}',
    #                 'key': f'ssh-ed25519 {member_pub_key}',
    #                 'user': 'root',
    #                 'follow': True,
    #                 'state': 'present',
    #             })
            
    #         if Validate.filled(member_host_key):
    #             self._append('ret.actions', {
    #                 '_meta': {
    #                     'hash': play_hash,
    #                     'module': 'ansible.builtin.known_hosts',
    #                     'host': host,
    #                 },
    #                 '_module': {
    #                     'become': True,
    #                 },
    #                 'key': f'{member_fqdn} ssh-ed25519 {member_host_key}',
    #                 'name': member_fqdn,
    #                 'state': 'present',
    #             })