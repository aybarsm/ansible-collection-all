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

        is_pve = self.role._is(host, 'pve')
        is_deploy_tagged = self.role._run_tag('pve.deploy')
        is_deploy_cluster_tagged = self.role._run_tag('pve.cluster.deploy')

        if is_pve and (is_deploy_tagged or is_deploy_cluster_tagged):
            self._resolve_pve(host)
            # self._resolve_pve_deployment(host)
            # self._resolve_pve_cluster_preparations(host)
        
        self.role._set('ret', self.role.cache.get(f'hosts.{host}'))
    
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
    
    def _resolve_pve_cluster_preparations(self, host: str)-> None:        
        self._resolve_pve_cluster_ssh_public_key(host)
        self._resolve_pve_cluster_host_key(host)
        self._resolve_pve_cluster_hosts_file(host)
    
    def _resolve_pve_cluster_ssh_public_key(self, host: str)-> None:
        pub_key_exists = Validate.truthy(self.role.host_vars(host, 'proxmox__stat_cluster_root_user_ssh_public_key.stat.exists'))
        
        if pub_key_exists:
            pub_key = self.role.host_vars(host, 'proxmox__get_cluster_root_user_ssh_public_key.content')
        else:
            pub_key = self.role.host_vars(host, 'proxmox__exec_cluster_root_user.ssh_public_key')
    
        if Validate.blank(pub_key):
            return
        
        pub_key = str(pub_key).strip()
        pub_key = Helper.b64_decode(pub_key).strip() if pub_key_exists else pub_key
        pub_key = re.sub(r'\\s+', ' ', pub_key)
        pub_key = re.search(fr'{re.escape('ssh-ed25519')}\s(\S+)', pub_key)
        if not pub_key:
            return
        
        pub_key = str(pub_key.group(1)).strip()
        self.role.cache.set(f'hosts.{host}.node.pub_key', pub_key)
    
    def _resolve_pve_cluster_host_key(self, host: str)-> None:
        host_key = self.role.host_vars(host, 'proxmox__get_cluster_host_key_file.content')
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
        hosts_file_raw = self.role.host_vars(host, 'proxmox__get_cluster_hosts_file.content')
        if Validate.blank(hosts_file_raw):
            return

        hosts_file_raw = str(hosts_file_raw).strip()
        hosts_file_raw = Helper.b64_decode(hosts_file_raw).strip()
        hosts_file_raw = list(Data.get(self.role._lookup(
            'aybarsm.all.role_network',
            op='parse_hosts_file',
            config={'content': hosts_file_raw},
            flat_ret=True
        ), 'result', []))

        cluster_name = self.role._get_pve(host, 'cluster.name')
        cluster_links = self.role._get_pve_cluster(cluster_name, 'links')
        cluster_hostnames = self.role._get_pve_cluster(cluster_name, 'hostnames')
        cluster_fqdns = self.role._get_pve_cluster(cluster_name, 'fqdns')
        cluster_host_entries = cluster_hostnames + cluster_fqdns
        markers = [
            self.role._CONF['markers']['pve']['cluster']['hosts_file_adjusted'],
            self.role._CONF['markers']['pve']['cluster']['hosts_file_cluster'],
        ]
        
        reject = []
        temp_blank_raw = []
        hosts_file = []
        for idx, entry in enumerate(hosts_file_raw):
            if idx in reject:
                continue
            
            if 'raw' in entry:
                raw = str(entry['raw']).strip()
                is_begin_blank = Validate.blank(hosts_file) and Validate.blank(raw)
                is_marker_line = raw.startswith('#') and Validate.str_endswith(raw, *markers)
                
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