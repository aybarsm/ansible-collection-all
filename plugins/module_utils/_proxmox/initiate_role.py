from typing import Any
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class InitiateRole():
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        play = Helper.play_meta(self.role.vars(), make_cache=True)
        self.role.set_cache(Cache.load(play['cache_file']))
        self.role._meta_set('conf.cache.loaded', True)

        role_vars = list(set(Data.where(
            list(self.role.vars(default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))
        
        for role_var in role_vars:
            cfg_key = Str.chop_start(role_var, 'proxmox__')
            
            self.role.cache.set(f'role.cfg.{cfg_key}', self.role._template(self.role.vars(role_var)))

        for host in self.role.play_batch():
            self._resolve_host_role_vars(host)
            self._resolve_host_cfg(host)
        
        for host in self.role.play_batch():
            self._validate_host_cfg(host)
        
        self._resolve_pve_clusters()
        self.role._set('ret.data', Helper.copy(self.role.cache.all()))

        if self.role._filled('ret.errors'):
            self.role.finalise()
    
    def _resolve_host_role_vars(self, host: str)-> None:
        host_role_vars = list(set(Data.where(
            list(self.role.host_vars(host=host, default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))

        self.role.cache.set(f'hosts.{host}.host', host)

        for role_var in host_role_vars:
            cfg_key = Str.chop_start(role_var, 'proxmox__')

            if self.role.host_vars_has(host, role_var):
                cfg_val=self.role.host_vars(host, role_var)
            
            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', self.role._template(cfg_val))
        
        for cfg_key, cfg_val in self.role.cache.get('role.cfg', {}).items():
            if self.role.cache.has(f'hosts.{host}.cfg.{cfg_key}') or cfg_key not in self.role._CONF['default_role_cfg']:
                continue

            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', Helper.copy(cfg_val))
    
    def _resolve_host_cfg(self, host: str)-> None:
        cfg = self.role._get_host_cfg(host)

        node_roles = cfg.get('node_roles', [])
        node_domain = str(cfg.get_filled('node_domain', '', type='str')).strip().strip('.').strip()
        node_hostname = str(cfg.get_filled('node_hostname', '', type='str')).strip().strip('.').strip()
        node_fqdn = node_hostname + ('.' + node_domain if Validate.filled(node_domain) else '')
        node_ssh_port = cfg.get('node_ssh_port')

        is_pve = 'pve' in node_roles
        is_pve_cluster = is_pve and cfg.filled('pve_cluster_inventory')

        self.role.cache.set(f'hosts.{host}.node.hostname', node_hostname)
        self.role.cache.set(f'hosts.{host}.node.domain', node_domain)
        self.role.cache.set(f'hosts.{host}.node.fqdn', node_fqdn)
        self.role.cache.set(f'hosts.{host}.node.ssh_port', node_ssh_port)
        self.role.cache.set(f'hosts.{host}.node.roles', node_roles)
        
        self.role.cache.set(f'hosts.{host}.is.pve', is_pve)
        self.role.cache.set(f'hosts.{host}.is.pve_cluster', is_pve_cluster)
        self.role.cache.set(f'hosts.{host}.is.pmg', 'pmg' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.pbs', 'pbs' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.ceph', 'ceph' in node_roles)

        if is_pve_cluster:
            cluster_name = cfg.get('pve_cluster_name', '')
            cluster_initatitor = cfg.get('pve_cluster_initatitor', '')
            cluster_inventory = cfg.get('pve_cluster_inventory', '')
            cluster_hosts = self.role._lookup(
                'ansible.builtin.inventory_hostnames', 
                cluster_inventory,
            )
            cluster_links = Data.where(
                list(set(cfg.get('pve_cluster_links', []))),
                lambda entry: Validate.is_ip(entry),
                default=[]
            )

            cluster_link_primary = cfg.get('pve_cluster_link_primary', '')
            if not Validate.is_ip(cluster_link_primary):
                cluster_link_primary = ''
            
            self.role.cache.set(f'hosts.{host}.pve.cluster.name', cluster_name)
            self.role.cache.set(f'hosts.{host}.pve.cluster.inventory', cluster_inventory)
            self.role.cache.set(f'hosts.{host}.pve.cluster.hosts', Helper.copy(cluster_hosts))
            self.role.cache.set(f'hosts.{host}.pve.cluster.initatitor', cluster_initatitor)
            self.role.cache.set(f'hosts.{host}.pve.cluster.links', Helper.copy(cluster_links))
            self.role.cache.set(f'hosts.{host}.pve.cluster.link_primary', cluster_link_primary)

            if self.role.cache.blank(f'pve.clusters.{cluster_name}'):
               self.role.cache.set(
                   f'pve.clusters.{cluster_name}', 
                    {
                       'name': cluster_name,
                       'initatitor': cluster_initatitor,
                       'inventory': cluster_inventory,
                       'hosts': Helper.copy(cluster_hosts),
                    }
                )
            
            self.role.cache.append(f'pve.clusters.{cluster_name}.hostnames', node_hostname, unique=True)
            self.role.cache.append(f'pve.clusters.{cluster_name}.fqdns', node_fqdn, unique=True)
            self.role.cache.append(f'pve.clusters.{cluster_name}.links', cluster_links, unique=True, extend=True)
    
    def _validate_host_cfg(self, host: str)-> None:
        node_fqdn = self.role._get_node_fqdn(host)
        node_hostname = self.role._get_node_hostname(host)
        node_roles = self.role._get_node_roles(host)
        node_ssh_port = self.role._get_node_ssh_port(host)

        if Validate.blank(node_hostname):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Missing node hostname'
            )
        
        if Validate.blank(node_roles):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Missing node roles'
            )
        
        if Validate.blank(node_ssh_port) or not Validate.is_int(node_ssh_port) or node_ssh_port < 1 or node_ssh_port > 65535:
            self.role._append(
                'ret.errors', 
                f'[{host}]: Invalid SSH port'
            )

        if not self.role._is(host, 'pve_cluster'):
            return

        cluster_name = self.role._get_pve_cluster_name(host)
        cluster_initatitor = self.role._get_pve_cluster_initatitor(host)
        cluster_inventory = self.role._get_pve_cluster_inventory(host)
        cluster_hosts = self.role._get_pve_cluster_hosts(host)
        cluster_missing = Data.difference(cluster_hosts, self.role.play_batch())
        cluster_links = self.role._get_pve_cluster_links(host)
        cluster_link_primary = self.role._get_pve_cluster_link_primary(host)

        invalid_cluster_name_hosts = []
        invalid_cluster_initatitors = []
        invalid_cluster_links = []
        invalid_cluster_fqdns = []

        is_cluster_name_valid = Validate.filled(cluster_name)
        is_cluster_initatitor_valid = Validate.filled(cluster_initatitor) and cluster_initatitor in self.role.play_batch()
        is_cluster_links_valid = Validate.filled(cluster_links)
        is_cluster_link_primary_valid = is_cluster_links_valid and cluster_link_primary in cluster_links

        if not is_cluster_name_valid:
            self.role._append(
                'ret.errors', 
                f'[{host}]: Invalid pve cluster name'
            )
        
        if not is_cluster_initatitor_valid:
            self.role._append(
                'ret.errors', 
                f'[{host}]: Invalid pve cluster initatitor host'
            )
        
        if not is_cluster_links_valid:
            self.role._append(
                'ret.errors', 
                f'[{host}]: Invalid pve cluster links (IPs)'
            )
        elif not is_cluster_link_primary_valid:
            self.role._append(
                'ret.errors', 
                f'[{host}]: Invalid pve cluster primary link (IPs)'
            )

        if Validate.blank(cluster_inventory):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Missing pve cluster inventory'
            )
        elif Validate.blank(cluster_hosts):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Missing pve cluster hosts (Cluster inventory could not be resolved)'
            )
        else:
            if len(cluster_missing) > 0:
                self.role._append(
                    'ret.errors', 
                    f'[{host}]: Pve cluster members [{', '. join(cluster_missing)}] are missing in the play'
                )
        
        for member in Data.difference(cluster_hosts, (cluster_missing + [host])):
            member_node_fqdn = self.role._get_node_fqdn(member)
            if member_node_fqdn == node_fqdn:
                invalid_cluster_fqdns.append(member)

            if is_cluster_name_valid:
                member_cluster_name = self.role._get_pve_cluster_name(member)
                if member_cluster_name != cluster_name:
                    invalid_cluster_name_hosts.append(member)
            
            if is_cluster_initatitor_valid:
                member_cluster_initatitor = self.role._get_pve_cluster_initatitor(member)
                if member_cluster_initatitor != cluster_initatitor:
                    invalid_cluster_initatitors.append(member)
            
            if is_cluster_links_valid:
                member_cluster_links = self.role._get_pve_cluster_links(member)
                if Validate.filled(Data.intersect(cluster_links, member_cluster_links)):
                    invalid_cluster_links.append(member)
        
        if Validate.filled(invalid_cluster_fqdns):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_fqdns)}] have duplicate node FQDNs'
            )
        
        if Validate.filled(invalid_cluster_name_hosts):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_name_hosts)}] have invalid cluster name defined'
            )
        
        if Validate.filled(invalid_cluster_initatitors):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_initatitors)}] have invalid cluster initatitor defined'
            )
        
        if Validate.filled(invalid_cluster_links):
            self.role._append(
                'ret.errors', 
                f'[{host}]: Pve cluster members [{', '. join(invalid_cluster_links)}] have duplicate cluster link entries'
            )
    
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