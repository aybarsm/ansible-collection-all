import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Utils, Validate

class RoleDataInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        self.role.set_cache(Fluent({
            'play': self.role.get_play_meta(),
            'role': {
                'conf': self.role._CONF.copy(),
            }
        }))

        # self._resolve_tags()
        # self._resolve_role_vars()

        # for host in self.role.play_batch():
        #     self._resolve_host_role_vars(host)
        #     self._resolve_host_role_var_types(host)
        #     self._resolve_host_cfg(host)
        
        # for host in self.role.play_batch():
        #     self._validate_host_cfg(host)
        
        self.role._set('ret', self.role.cache.all())
    
    def _resolve_tags(self) -> None:
        for tag_ in self.role._CONF['tags']:
            key_ = self.role._get_play_run_tag_key(tag_)
            self.role.cache.set(f'play.tags.{key_}', self.role.tag_eligible(tag_))

    def _resolve_role_vars(self) -> None:
        role_vars = list(set(Data.where(
            list(self.role.vars(default={}).keys()),
            lambda var_name: str(var_name).startswith('proxmox__'),
            default=[]
        )))
        
        for role_var in role_vars:
            cfg_key = Str.chop_start(role_var, 'proxmox__')
            
            self.role.cache.set(f'role.cfg.{cfg_key}', self.role._template(self.role.vars(role_var)))
    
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
            if self.role.cache.has(f'hosts.{host}.cfg.{cfg_key}') or cfg_key not in self.role._conf('default_role_cfg', []):
                continue

            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', cfg_val)
    
    def _resolve_host_role_var_types(self, host: str)-> None:
        for cfg_key, cfg_val in self.role._get_host_cfg(host, '', {}).items():
            cfg_val_type = self.role._conf(f'type_role_cfg.{cfg_key}')
            if Validate.blank(cfg_val_type):
                continue

            if cfg_val_type == 'truthy':
                cfg_val = Validate.truthy(cfg_val)
            elif cfg_val_type == 'falsy':
                cfg_val = Validate.falsy(cfg_val)
            elif cfg_val_type == 'iterable':
                cfg_val = Convert.to_iterable(cfg_val)
            elif cfg_val_type in ['int', 'integer']:
                cfg_val = int(cfg_val)
            elif cfg_val_type in ['str', 'string', 'text']:
                cfg_val = Convert.to_text(cfg_val)
            else:
                raise ValueError(f'Undefined role var type [{cfg_val_type}]')

            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', cfg_val)
    
    def _resolve_host_cfg(self, host: str)-> None:
        cfg = Fluent(self.role._get_host_cfg(host, '', {}))

        node_roles = cfg.get('node_roles', [])
        node_domain = str(cfg.get_filled('node_domain', '', type='str')).strip().strip('.').strip()
        node_hostname = str(cfg.get_filled('node_hostname', '', type='str')).strip().strip('.').strip()
        node_fqdn = node_hostname + ('.' + node_domain if Validate.filled(node_domain) else '')
        node_ssh_port = cfg.get('node_ssh_port')
        node_host_entries = list(set([node_fqdn, node_hostname]))

        is_pve = 'pve' in node_roles
        is_pve_cluster = is_pve and cfg.filled('pve_cluster_inventory')
        self.role.cache.set(f'hosts.{host}.node.hostname', node_hostname)
        self.role.cache.set(f'hosts.{host}.node.domain', node_domain)
        self.role.cache.set(f'hosts.{host}.node.fqdn', node_fqdn)
        self.role.cache.set(f'hosts.{host}.node.ssh_port', node_ssh_port)
        self.role.cache.set(f'hosts.{host}.node.roles', node_roles)
        self.role.cache.set(f'hosts.{host}.node.host_entries', node_host_entries)
        self.role.cache.set(f'hosts.{host}.node.hosts_all', node_host_entries)

        self.role.cache.set(f'hosts.{host}.is.pve', is_pve)
        self.role.cache.set(f'hosts.{host}.is.pve_cluster', is_pve_cluster)
        self.role.cache.set(f'hosts.{host}.is.pmg', 'pmg' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.pbs', 'pbs' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.ceph', is_pve and 'ceph' in node_roles)

        if is_pve:
            pve_has_chain = Validate.filled(cfg.get('pve_certificate_chain', ''))
            pve_has_key = Validate.filled(cfg.get('pve_certificate_key', ''))
            pve_has_key_pass = Validate.filled(cfg.get('pve_certificate_key_passphrase', ''))
            pve_has_cert_actions = is_pve_cluster or pve_has_chain or pve_has_key
            self.role.cache.set(f'hosts.{host}.has.pve.cert.chain', pve_has_chain)
            self.role.cache.set(f'hosts.{host}.has.pve.cert.key', pve_has_key)
            self.role.cache.set(f'hosts.{host}.has.pve.cert.key_pass', pve_has_key_pass)
            self.role.cache.set(f'hosts.{host}.has.pve.cert.actions', pve_has_cert_actions)
            self.role.cache.set(f'hosts.{host}.is.validate.pve.cert', pve_has_cert_actions)
            self.role.cache.set(f'hosts.{host}.is.required.pve.cert', is_pve_cluster)

        if is_pve_cluster:
            node_cluster_name = cfg.get('pve_cluster_name', '')
            node_cluster_initatitor = cfg.get('pve_cluster_initatitor', '')
            node_cluster_inventory = cfg.get('pve_cluster_inventory', '')
            node_cluster_hosts = self.role._lookup(
                'ansible.builtin.inventory_hostnames', 
                node_cluster_inventory,
            )

            node_cluster_links = Data.where(
                list(set(cfg.get('pve_cluster_links', []))),
                lambda entry: Validate.is_ip(entry),
                default=[]
            )

            node_hosts_all = list(set(node_host_entries + node_cluster_links))

            node_cluster_link_primary = cfg.get('pve_cluster_link_primary', '')
            if not Validate.is_ip(node_cluster_link_primary):
                node_cluster_link_primary = ''
            
            node_cluster_hosts_file = {
                'ip': node_cluster_link_primary,
                'hostname': node_hostname,
                'fqdn': node_fqdn,
            }

            self.role.cache.set(f'hosts.{host}.node.hosts_all', node_hosts_all)
            self.role.cache.set(f'hosts.{host}.pve.cluster.name', node_cluster_name)
            self.role.cache.set(f'hosts.{host}.pve.cluster.inventory', node_cluster_inventory)
            self.role.cache.set(f'hosts.{host}.pve.cluster.hosts', node_cluster_hosts)
            self.role.cache.set(f'hosts.{host}.pve.cluster.initatitor', node_cluster_initatitor)
            self.role.cache.set(f'hosts.{host}.pve.cluster.links', node_cluster_links)
            self.role.cache.set(f'hosts.{host}.pve.cluster.link_primary', node_cluster_link_primary)
            self.role.cache.set(f'hosts.{host}.pve.cluster.link_priorities', cfg.get('pve_cluster_link_priorities'))
            self.role.cache.set(f'hosts.{host}.pve.cluster.node_id', cfg.get('pve_cluster_node_id'))
            self.role.cache.set(f'hosts.{host}.pve.cluster.votes', cfg.get('pve_cluster_votes'))

            if self.role.cache.blank(f'pve.clusters.{node_cluster_name}'):
               self.role.cache.set(
                   f'pve.clusters.{node_cluster_name}', 
                    {
                       'name': node_cluster_name,
                       'initatitor': node_cluster_initatitor,
                       'inventory': node_cluster_inventory,
                       'hosts': node_cluster_hosts,
                    }
                )
            
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.hostnames', node_hostname, unique=True, sort=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.fqdns', node_fqdn, unique=True, sort=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.host_entries', node_host_entries, unique=True, sort=True, extend=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.hosts_all', node_hosts_all, unique=True, sort=True, extend=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.links', node_cluster_links, unique=True, sort=True, extend=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.links_primary', node_cluster_link_primary, sort=True, unique=True)
            self.role.cache.append(f'pve.clusters.{node_cluster_name}.hosts_file', node_cluster_hosts_file)

    def _validate_host_cfg(self, host: str)-> None:
        self._validate_host_cfg_basics(host)
        
        is_pve = self.role._is(host, 'pve')
        is_deploy_tagged = self.role._run_tag('pve.deploy')
        is_deploy_cluster_tagged = self.role._run_tag('pve.cluster.deploy')

        if self.role._has(host, 'validation.errors') or not is_pve or (not is_deploy_tagged and not is_deploy_cluster_tagged):
            return

        self._validate_host_cfg_pve_certs(host)

        is_pve_cluster = self.role._is(host, 'pve_cluster')
        if self.role._has(host, 'validation.errors') or not is_pve_cluster or not is_deploy_cluster_tagged:
            return
        
        self._validate_host_cfg_pve_cluster(host)
    
    def _validate_host_cfg_basics(self, host: str)-> None:
        node_hostname = self.role._get_node(host, 'hostname')
        node_roles = self.role._get_node(host, 'roles')
        node_ssh_port = self.role._get_node(host, 'ssh_port')

        if Validate.blank(node_hostname):
            self._add_error(host, 'Missing node hostname')
        
        if Validate.blank(node_roles):
            self._add_error(host, 'Missing node roles')
        
        if Validate.blank(node_ssh_port) or not Validate.is_int(node_ssh_port) or node_ssh_port < 1 or node_ssh_port > 65535:
            self._add_error(host, 'Invalid SSH port')
    
    def _validate_host_cfg_pve_cluster(self, host: str)-> None:
        node_fqdn = self.role._get_node(host, 'fqdn')
        node_cluster_name = self.role._get_host_pve_cluster(host, 'name')
        node_cluster_initatitor = self.role._get_host_pve_cluster(host, 'initatitor')
        node_cluster_inventory = self.role._get_host_pve_cluster(host, 'inventory')
        node_cluster_hosts = self.role._get_host_pve_cluster(host, 'hosts')
        node_cluster_missing = Data.difference(node_cluster_hosts, self.role.play_batch())
        node_cluster_links = self.role._get_host_pve_cluster(host, 'links')
        node_cluster_link_primary = self.role._get_host_pve_cluster(host, 'link_primary')

        invalid_cluster_name_hosts = []
        invalid_cluster_initatitors = []
        invalid_cluster_links = []
        invalid_cluster_fqdns = []

        is_cluster_name_valid = Validate.filled(node_cluster_name)
        is_cluster_initatitor_valid = Validate.filled(node_cluster_initatitor) and node_cluster_initatitor in self.role.play_batch()
        is_cluster_links_valid = Validate.filled(node_cluster_links)
        is_cluster_link_primary_valid = is_cluster_links_valid and node_cluster_link_primary in node_cluster_links

        if not is_cluster_name_valid:
            self._add_error(host, 'Invalid pve cluster name')
        
        if not is_cluster_initatitor_valid:
            self._add_error(host, 'Invalid pve cluster initatitor host')
        
        if not is_cluster_links_valid:
            self._add_error(host, 'Invalid pve cluster links (IPs)')
        elif not is_cluster_link_primary_valid:
            self._add_error(host, 'Invalid pve cluster primary link (IPs)')

        if Validate.blank(node_cluster_inventory):
            self._add_error(host, 'Missing pve cluster inventory')
        elif Validate.blank(node_cluster_hosts):
            self._add_error(host, 'Missing pve cluster hosts (Cluster inventory could not be resolved)')
        else:
            if len(node_cluster_missing) > 0:
                self._add_error(host, f'Pve cluster members [{', '. join(node_cluster_missing)}] are missing in the play')
        
        for member in Data.difference(node_cluster_hosts, (node_cluster_missing + [host])):
            member_node_fqdn = self.role._get_node(member, 'fqdn')
            if member_node_fqdn == node_fqdn:
                invalid_cluster_fqdns.append(member)

            if is_cluster_name_valid:
                member_cluster_name = self.role._get_host_pve_cluster(member, 'name')
                if member_cluster_name != node_cluster_name:
                    invalid_cluster_name_hosts.append(member)
            
            if is_cluster_initatitor_valid:
                member_cluster_initatitor = self.role._get_host_pve_cluster(member, 'initatitor')
                if member_cluster_initatitor != node_cluster_initatitor:
                    invalid_cluster_initatitors.append(member)
            
            if is_cluster_links_valid:
                member_cluster_links = self.role._get_host_pve_cluster(member, 'links')
                if Validate.filled(Data.intersect(node_cluster_links, member_cluster_links)):
                    invalid_cluster_links.append(member)
        
        if Validate.filled(invalid_cluster_fqdns):
            self._add_error(host, f'Pve cluster members [{', '. join(invalid_cluster_fqdns)}] have duplicate node FQDNs')
        
        if Validate.filled(invalid_cluster_name_hosts):
            self._add_error(host, f'Pve cluster members [{', '. join(invalid_cluster_name_hosts)}] have invalid cluster name defined')
        
        if Validate.filled(invalid_cluster_initatitors):
            self._add_error(host, f'Pve cluster members [{', '. join(invalid_cluster_initatitors)}] have invalid cluster initatitor defined')
        
        if Validate.filled(invalid_cluster_links):
            self._add_error(host, f'Pve cluster members [{', '. join(invalid_cluster_links)}] have duplicate cluster link entries')
    
    def _validate_host_cfg_pve_certs(self, host: str)-> None:
        has_chain = self.role._has(host, 'pve.cert.chain')
        has_key = self.role._has(host, 'pve.cert.key')
        validate_cert = self.role._is(host, 'validate.pve.cert')

        if validate_cert and not has_chain:
            self._add_error(host, 'Node certificate chain is missing')
        
        if validate_cert and not has_key:
            self._add_error(host, 'Node certificate key is missing')
        
        if self.role._has(host, 'validation.errors') or not validate_cert:
            return
        
        is_pve_cluster = self.role._is(host, 'pve_cluster')
        node_hostname = self.role._get_node(host, 'hostname')
        node_fqdn = self.role._get_node(host, 'fqdn')
        node_cert_chain = self.role._get_host_cfg(host, 'pve_certificate_chain')
        node_cert_key = self.role._get_host_cfg(host, 'pve_certificate_key')
        node_cert_key_passphrase = self.role._get_host_cfg(host, 'pve_certificate_key_passphrase')
        node_cert_key_has_pass = self.role._has(host, 'pve.cert.key_pass')
        cert_required_subjects = [f'DNS:{node_hostname}', f'DNS:{node_fqdn}']

        if is_pve_cluster:
            cluster_links = self.role._get_host_pve_cluster(host, 'links')
            cert_required_subjects.extend(Data.map(cluster_links, lambda entry: f'IP:{entry}'))

        cert_required_subjects = list(set(cert_required_subjects))
        cert_subjects_missing = []

        cert_info = self.role._exec_module(**{
            'module_name': 'community.crypto.x509_certificate_info',
            'module_args': {
                'content': node_cert_chain
            }
        })
        cert_subjects = []
        cert_common_name = Data.get(cert_info, 'subject.commonName')
        cert_subjects_alt = Data.get(cert_info, 'subject_alt_name')

        if Validate.filled(cert_common_name):
            cert_subjects.append(f'DNS:{cert_common_name}')
        
        if Validate.filled(cert_subjects_alt):
            cert_subjects.extend(cert_subjects_alt)
        
        cert_subjects = list(set(cert_subjects))
        cert_subjects_missing = Data.difference(cert_required_subjects, cert_subjects)
            
        if Validate.filled(cert_subjects_missing):
            self._add_error(host, f'Pve certificate chain missing [{', '. join(cert_subjects_missing)}] subjects')
            return
            
        not_before = Utils.crypto_get_relative_time_option(
            input_string = cert_info['not_before'],
            input_name = 'not_before',
            with_timezone = True,
        )
        not_after = Utils.crypto_get_relative_time_option(
            input_string = cert_info['not_after'],
            input_name = 'not_after',
            with_timezone = True,
        )

        self.role.cache.set(f'hosts.{host}.pve.cert.fingerprints', cert_info['fingerprints'])
        self.role.cache.set(f'hosts.{host}.pve.cert.not_before', int(not_before.timestamp()))
        self.role.cache.set(f'hosts.{host}.pve.cert.not_after', int(not_after.timestamp()))
        
        key_info_args = {
            'module_name': 'community.crypto.openssl_privatekey_info',
            'module_args': {
                'content': node_cert_key,
                'return_private_key_data': True
            }
        }

        if node_cert_key_has_pass:
            Data.set_(key_info_args, 'module_args.passphrase', node_cert_key_passphrase)

        key_info = self.role._exec_module(**key_info_args)
        if Validate.truthy(key_info.get('failed')):
            self._add_error(host, f'Node certificate key error: {key_info['msg']}')
            return
        
        cert_pub_key = str(cert_info['public_key']).strip()
        key_pub_key = str(key_info['public_key']).strip()

        if cert_pub_key != key_pub_key:
            self._add_error(host, f'Node certificate chain and private key public keys are not matching')
            return
        
    def _resolve_pve_clusters(self)-> None:
        for name_ in self.role._get_pve_clusters():
            ssh_config_content = []
            ssh_ports = {}

            for host in self.role._get_pve_cluster(name_, 'hosts', []):
                host_ssh_port = str(self.role._get_node(host, 'ssh_port'))
                host_ssh_hosts = [self.role._get_node(host, 'fqdn'), self.role._get_node(host, 'hostname')]
                host_ssh_hosts.extend(self.role._get_host_pve_cluster(host, 'links'))
                Data.append(ssh_ports, host_ssh_port, host_ssh_hosts, unique=True, extend=True)
            
            for ssh_port, ssh_hosts in ssh_ports.items():
                ssh_hosts.sort()
                ssh_config_content.append(f'Host {' '.join(ssh_hosts)}')
                ssh_config_content.append(Str.pad_left(f'Port {ssh_port}', dent=True))
                ssh_config_content.append(Str.pad_left('User root', dent=True))
                ssh_config_content.append(Str.pad_left('IdentityFile /root/.ssh/id_ed25519', dent=True))

            self.role.cache.set(f'pve.clusters.{name_}.ssh.config.content', ssh_config_content)

    def _add_error(self, host: str, message: str)-> None:
        message = message.strip()
        self.role.cache.append(
            'errors', 
            f'[{host}]: {message}'
        )

        self.role.cache.set(f'hosts.{host}.has.validation.errors', True)