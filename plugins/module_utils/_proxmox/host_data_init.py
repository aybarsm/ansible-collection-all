from typing import Iterable, Optional, Mapping
import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.channel import Channel

class HostDataInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        host = self.role.host()
        self.role.set_cache(Fluent(self.role.vars('proxmox__data.result', {})))

        if self.role._is(host, 'pve'):
            self._resolve_pve(host)
            
            if self.role._is_pve_cluster(host):
                self._resolve_pve_cluster_preparations(host)
                self._resolve_pve_cluster(host)
        
        self.role._set('ret', self.role._get_host(host, '', {}))
    
    def _resolve_pve(self, host: str)-> None:
        cluster_ = self.role._pve_sh('get', 'cluster/status')
        local = Data.first(
            cluster_,
            lambda entry: Validate.is_truthy(Data.get(entry, 'local')),
            default={},
        )
        node_ = Data.get(local, 'name')

        version_ = self.role._pve_sh('get', 'version')
        nodes_ = self.role._pve_sh('get', 'nodes')
        
        repos_ = []
        certs_ = []
        if Validate.filled(node_):
            repos_ = self.role._pve_sh('get', f'nodes/{node_}/apt/repositories')
            certs_ = self.role._pve_sh('get', f'/nodes/{node_}/certificates/info')

        self.role.cache.set(f'hosts.{host}.pve.info._meta.node', node_)
        self.role.cache.set(f'hosts.{host}.pve.info.cluster', cluster_)
        self.role.cache.set(f'hosts.{host}.pve.info.version', version_)
        self.role.cache.set(f'hosts.{host}.pve.info.nodes', nodes_)
        self.role.cache.set(f'hosts.{host}.pve.info.repos', repos_)
        self.role.cache.set(f'hosts.{host}.pve.info.certs', certs_)
            
    def _resolve_pve_cluster(self, host: str)-> None:
        self._resolve_cm_status(host)
    
    def _resolve_cm_status(self, host: str)-> None:
        cm_status = self.role._pve_cm('status', no_exception=True, clean_lines=True)
        cluster_missing = cm_status.get('rc', 1) != 0 and Validate.str_is_regex(
            cm_status.get('lines', []),
            self.role._conf('regex.pvecm.cluster_missing')
        )
        cluster_initatitor = self.role._get_host_pve_cluster(host, 'initatitor')

        self.role.cache.set(f'hosts.{host}.pvecm.info.status', cm_status)
        self.role.cache.set(f'hosts.{host}.is.pve_cluster_missing', cluster_missing)
        
        if cluster_initatitor == host:
            if cluster_missing:
                self._resolve_cm_init_cluster(host)
            else:
                cluster_join_ = self.role._pve_sh('get', 'cluster/config/join')
                self.role.cache.set(f'hosts.{host}.pve.info.cluster_join', cluster_join_)
    
    def _resolve_cm_init_cluster(self, host: str)-> None:
        kwargs = Data.only_with(
            self.role._get_host_pve_cluster(host, '', {}),
            'name', 'link_primary', 'links', 'link_priorities', 'nodeid', 'votes',
            default={}
        )

        kwargs['method'] = 'create' #type: ignore
        
        kwargs = self.role._to_pve_cm_cluster_action(**kwargs) #type: ignore

        self.role.cache.append(
            f'hosts.{host}.actions',
            self.role.to_module_action('aybarsm.utils.pve_cm', host, **kwargs)
        )

        self.role.cache.set(f'hosts.{host}.is.pve_cluster_create', True)

    def _resolve_pve_cluster_preparations(self, host: str)-> None:
        self._resolve_pve_cluster_ssh_public_key(host)
        self._resolve_pve_cluster_ssh_known_hosts(host)
        self._resolve_pve_cluster_host_public_key(host)
        self._resolve_pve_cluster_hosts_file(host)
    
    def _resolve_pve_cluster_ssh_public_key(self, host: str)-> None:
        file_exists = Validate.truthy(self.role.host_vars(host, self.role._conf('tasks.pve_c.stat_ssh_key')))
        
        if file_exists:
            pub_key = self.role.host_vars(host, self.role._conf('tasks.pve_c.content_ssh_key'))
        else:
            pub_key = self.role.host_vars(host, self.role._conf('tasks.pve_c.ssh_key'))
    
        if Validate.blank(pub_key):
            return
        
        pub_key = str(pub_key).strip()
        pub_key = Helper.b64_decode(pub_key).strip() if file_exists else pub_key
        pub_key = re.sub(r'\\s+', ' ', pub_key)
        pub_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', pub_key)
        if not pub_key:
            return
        
        pub_key = str(pub_key.group(1)).strip()
        self.role.cache.set(f'hosts.{host}.node.pub_key', pub_key)
    
    def _resolve_pve_cluster_ssh_known_hosts(self, host: str)-> None:
        known_hosts_raw = self.role.host_vars(host, self.role._conf('tasks.pve_c.content_known_hosts'))
    
        if Validate.blank(known_hosts_raw):
            return
        
        known_hosts_raw = str(known_hosts_raw).strip()
        known_hosts_raw = Helper.b64_decode(known_hosts_raw).strip()
        known_hosts = []

        if Validate.blank(known_hosts_raw):
            self.role.cache.set(f'hosts.{host}.node.known_hosts', known_hosts)
            return
        
        known_hosts_raw = Helper.from_file_known_hosts(known_hosts_raw)
        markers = Data.only_with([
            self.role._conf('markers.pve.cluster.known_hosts'),
        ], filled=True)

        reject = []
        temp_blank_raw = []
        for idx, entry in enumerate(known_hosts_raw):
            if idx in reject:
                continue
            
            if 'raw' in entry:
                raw = str(entry['raw']).strip()
                is_begin_blank = Validate.blank(known_hosts) and Validate.blank(raw)
                is_marker_line = Validate.filled(markers) and raw.startswith('#') and Validate.str_endswith(raw, *markers)
                
                if is_marker_line:
                    self.role.cache.increase(f'hosts.{host}._meta.node.markers.known_hosts')
                    
                    is_prev_raw = len(known_hosts) > 0 and 'raw' in known_hosts[-1]
                    if is_prev_raw and str(known_hosts[-1]['raw']).strip() == '#':
                        known_hosts.pop()
                    
                    is_next_raw = Data.has(known_hosts, idx+1) and 'raw' in known_hosts[idx+1]
                    if is_next_raw and str(known_hosts[idx+1]['raw']).strip() == '#':
                        reject.append(idx+1)


                if is_begin_blank or is_marker_line:
                    continue
                
                if Validate.blank(raw):
                    temp_blank_raw.append(entry)
                    continue
            
            if Validate.filled(temp_blank_raw):
                known_hosts.extend(temp_blank_raw)
                temp_blank_raw = []
            
            known_hosts.append(entry)

        self.role.cache.set(f'hosts.{host}.node.known_hosts', known_hosts)
    
    def _resolve_pve_cluster_host_public_key(self, host: str)-> None:
        host_key = self.role.host_vars(host, self.role._conf('tasks.pve_c.content_host_key'))
        if Validate.blank(host_key):
            return
        
        host_key = str(host_key).strip()
        host_key = Helper.b64_decode(host_key).strip()
        host_key = re.sub(r'\\s+', ' ', host_key)
        host_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', host_key)
        if not host_key:
            return
        
        host_key = str(host_key.group(1)).strip()
        self.role.cache.set(f'hosts.{host}.node.host_key', host_key)
    
    def _resolve_pve_cluster_hosts_file(self, host: str)-> None:
        hosts_file_raw = self.role.host_vars(host, self.role._conf('tasks.pve_c.content_hosts'))
        if Validate.blank(hosts_file_raw):
            return

        hosts_file_raw = str(hosts_file_raw).strip()
        hosts_file_raw = Helper.b64_decode(hosts_file_raw).strip()
        hosts_file_raw = Helper.from_file_hosts(hosts_file_raw)

        cluster_name = self.role._get_host_pve_cluster(host, 'name')
        cluster_links = self.role._get_pve_cluster(cluster_name, 'links')
        cluster_hostnames = self.role._get_pve_cluster(cluster_name, 'hostnames')
        cluster_fqdns = self.role._get_pve_cluster(cluster_name, 'fqdns')
        cluster_host_entries = cluster_hostnames + cluster_fqdns
        markers = Data.only_with([
            self.role._conf('markers.pve.cluster.hosts_file_adjusted'),
            self.role._conf('markers.pve.cluster.hosts_file_cluster'),
        ], filled=True)
        
        reject = []
        temp_blank_raw = []
        hosts_file = []
        for idx, entry in enumerate(hosts_file_raw):
            if idx in reject:
                continue
            
            if 'raw' in entry:
                raw = str(entry['raw']).strip()
                is_begin_blank = Validate.blank(hosts_file) and Validate.blank(raw)
                is_marker_line = Validate.filled(markers) and raw.startswith('#') and Validate.str_endswith(raw, *markers)
                
                if is_marker_line:
                    self.role.cache.increase(f'hosts.{host}._meta.node.markers.hosts_file')
                    
                    is_prev_raw = len(hosts_file) > 0 and 'raw' in hosts_file[-1]
                    if is_prev_raw and str(hosts_file[-1]['raw']).strip() == '#':
                        hosts_file.pop()
                    
                    is_next_raw = Data.has(hosts_file_raw, idx+1) and 'raw' in hosts_file_raw[idx+1]
                    if is_next_raw and str(hosts_file_raw[idx+1]['raw']).strip() == '#':
                        reject.append(idx+1)


                if is_begin_blank or is_marker_line:
                    continue
                
                if Validate.blank(raw):
                    temp_blank_raw.append(entry)
                    continue
            
            if entry.get('ip') in cluster_links or Validate.contains(cluster_host_entries, *[entry.get('hostname'), entry.get('fqdn')]):
                continue

            if Validate.filled(temp_blank_raw):
                hosts_file.extend(temp_blank_raw)
                temp_blank_raw = []
            
            hosts_file.append(entry)
        
        self.role.cache.set(f'hosts.{host}.node.hosts_file', hosts_file)