import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent

class RoleDataInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        self.role.set_cache(Fluent({
            'play': Helper.play_meta(self.role.vars()),
            'role': {
                'conf': self.role._CONF.copy(),
            }
        }))
        self._resolve_tags()
        self._resolve_role_vars()

        for host in self.role.play_batch():
            self._resolve_host_role_vars(host)
            self._resolve_host_role_var_types(host)
            self._resolve_host_cfg(host)
        
        for host in self.role.play_batch():
            self._validate_host_cfg(host)
        
        self.role._set('ret', Helper.copy(self.role.cache.all()))
    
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
            if self.role.cache.has(f'hosts.{host}.cfg.{cfg_key}') or cfg_key not in self.role._CONF['default_role_cfg']:
                continue

            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', Helper.copy(cfg_val))
    
    def _resolve_host_role_var_types(self, host: str)-> None:
        for cfg_key, cfg_val in self.role.cache.get(f'hosts.{host}.cfg').items():
            cfg_val_type = Data.get(self.role._CONF, f'type_role_cfg.{cfg_key}')
            if Validate.blank(cfg_val_type):
                continue

            if cfg_val_type == 'truthy':
                cfg_val = Validate.truthy(cfg_val)
            elif cfg_val_type == 'falsy':
                cfg_val = Validate.falsy(cfg_val)
            elif cfg_val_type == 'iterable':
                cfg_val = Helper.to_iterable(cfg_val)
            elif cfg_val_type in ['int', 'integer']:
                cfg_val = int(cfg_val)
            elif cfg_val_type in ['str', 'string', 'text']:
                cfg_val = Helper.to_text(cfg_val)
            else:
                raise ValueError(f'Undefined role var type [{cfg_val_type}]')

            self.role.cache.set(f'hosts.{host}.cfg.{cfg_key}', cfg_val)
    
    def _resolve_host_cfg(self, host: str)-> None:
        cfg = self.role._get_host_cfg(host)

        node_roles = cfg.get('node_roles', [])
        node_domain = str(cfg.get_filled('node_domain', '', type='str')).strip().strip('.').strip()
        node_hostname = str(cfg.get_filled('node_hostname', '', type='str')).strip().strip('.').strip()
        node_fqdn = node_hostname + ('.' + node_domain if Validate.filled(node_domain) else '')
        node_ssh_port = cfg.get('node_ssh_port')
        is_node_secure_sshd = Validate.truthy(cfg.get('node_secure_sshd'))

        is_pve = 'pve' in node_roles
        is_pve_cluster = is_pve and cfg.filled('pve_cluster_inventory')
        self.role.cache.set(f'hosts.{host}.node.hostname', node_hostname)
        self.role.cache.set(f'hosts.{host}.node.domain', node_domain)
        self.role.cache.set(f'hosts.{host}.node.fqdn', node_fqdn)
        self.role.cache.set(f'hosts.{host}.node.ssh_port', node_ssh_port)
        self.role.cache.set(f'hosts.{host}.node.roles', node_roles)
        
        self.role.cache.set(f'hosts.{host}.is.node.secure_sshd', is_node_secure_sshd)
        self.role.cache.set(f'hosts.{host}.is.pve', is_pve)
        self.role.cache.set(f'hosts.{host}.is.pve_cluster', is_pve_cluster)
        self.role.cache.set(f'hosts.{host}.is.pmg', 'pmg' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.pbs', 'pbs' in node_roles)
        self.role.cache.set(f'hosts.{host}.is.ceph', 'ceph' in node_roles)
    
        # if is_node_secure_sshd and self.role._is_play_deployment():
        #     self.role.cache.append(
        #         f'hosts.{host}.node.sshd.secure.config.content', 
        #         ['PermitRootLogin no', 'PasswordAuthentication no'],
        #         extend = True,
        #     )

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
            
            cluster_hosts_file = {
                'ip': cluster_link_primary,
                'hostname': node_hostname,
                'fqdn': node_fqdn,
            }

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
            self.role.cache.append(f'pve.clusters.{cluster_name}.links_primary', cluster_link_primary, unique=True)
            self.role.cache.append(f'pve.clusters.{cluster_name}.hosts_file', cluster_hosts_file)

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
        node_hostname = self.role._get_node_hostname(host)
        node_roles = self.role._get_node_roles(host)
        node_ssh_port = self.role._get_node_ssh_port(host)

        if Validate.blank(node_hostname):
            self._add_error(host, 'Missing node hostname')
        
        if Validate.blank(node_roles):
            self._add_error(host, 'Missing node roles')
        
        if Validate.blank(node_ssh_port) or not Validate.is_int(node_ssh_port) or node_ssh_port < 1 or node_ssh_port > 65535:
            self._add_error(host, 'Invalid SSH port')
    
    def _validate_host_cfg_pve_cluster(self, host: str)-> None:
        node_fqdn = self.role._get_node_fqdn(host)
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
            self._add_error(host, 'Invalid pve cluster name')
        
        if not is_cluster_initatitor_valid:
            self._add_error(host, 'Invalid pve cluster initatitor host')
        
        if not is_cluster_links_valid:
            self._add_error(host, 'Invalid pve cluster links (IPs)')
        elif not is_cluster_link_primary_valid:
            self._add_error(host, 'Invalid pve cluster primary link (IPs)')

        if Validate.blank(cluster_inventory):
            self._add_error(host, 'Missing pve cluster inventory')
        elif Validate.blank(cluster_hosts):
            self._add_error(host, 'Missing pve cluster hosts (Cluster inventory could not be resolved)')
        else:
            if len(cluster_missing) > 0:
                self._add_error(host, f'Pve cluster members [{', '. join(cluster_missing)}] are missing in the play')
        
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
        node_hostname = self.role._get_node_hostname(host)
        node_fqdn = self.role._get_node_fqdn(host)
        node_cert_chain = self.role._get_cfg(host, 'pve_certificate_chain')
        node_cert_key = self.role._get_cfg(host, 'pve_certificate_key')
        node_cert_key_passphrase = self.role._get_cfg(host, 'pve_certificate_key_passphrase')
        node_cert_key_has_pass = self.role._has(host, 'pve.cert.key_pass')
        cert_required_subjects = [f'DNS:{node_hostname}', f'DNS:{node_fqdn}']

        if is_pve_cluster:
            cluster_links = self.role._get_pve_cluster_links(host)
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
            
        not_before = Helper.crypto_get_relative_time_option(
            input_string = cert_info['not_before'],
            input_name = 'not_before',
            with_timezone = True,
        )
        not_after = Helper.crypto_get_relative_time_option(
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
            Data.set(key_info_args, 'module_args.passphrase', node_cert_key_passphrase)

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

    def _add_error(self, host: str, message: str)-> None:
        message = message.strip()
        self.role.cache.append(
            'errors', 
            f'[{host}]: {message}'
        )

        self.role.cache.set(f'hosts.{host}.has.validation.errors', True)