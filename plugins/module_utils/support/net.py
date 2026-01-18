

@dt.dataclass(kw_only=True, frozen=True)
class IPCtrl(DataclassMappingMixin):
    pub: bool = dt.field()
    pri: bool = dt.field()
    loopback: bool = dt.field()
    unicast: bool = dt.field()
    multicast: bool = dt.field()
    reserved: bool = dt.field()
    link_local: bool = dt.field()
    v4_compat: bool = dt.field()
    v4_mapped: bool = dt.field()

@dt.dataclass(kw_only=True, frozen=True)
class IPShort(DataclassMappingMixin):
    cidr: str = dt.field()
    addr: str = dt.field()
    net: str = dt.field()
    prefix: int = dt.field()
    size: int = dt.field()
    netmask: str = dt.field()
    broadcast: t.Optional[str] = dt.field()
    version: t.Literal[4, 6] = dt.field()
    proto: t.Literal['v4', 'v6'] = dt.field()
    ctrl: IPCtrl = dt.field()

    @classmethod
    def make(cls, data: t.Any, /) -> te.Self:
        if isinstance(data, IPShort):
            return data if type(data) is cls else cls(data) # type: ignore[assignment]
        
        ip = App.Convert.To.Net.IP.safe(data)
        if ip == None:
            raise ValueError(f'Invalid input provided [{str(data)}] for IP Info')
        
        ret = {
            'cidr': App.Str.finish(str(ip.ip), f'/{str(ip.prefixlen)}'),
            'addr': str(ip.ip),
            'net': App.Str.finish(str(ip.network), f'/{str(ip.prefixlen)}'),
            'prefix': ip.prefixlen,
            'size': ip.size,
            'netmask': str(ip.netmask),
            'broadcast': str(ip.broadcast),
            'version': ip.version,
            'proto': f'v{str(ip.version)}',
            'ctrl': {
                'pub': ip.ip.is_global(),
                'pri': not ip.ip.is_global(),
                'loopback': ip.is_loopback(),
                'unicast': ip.is_unicast(),
                'multicast': ip.is_multicast(),
                'reserved': ip.is_reserved(),
                'link_local': ip.is_link_local(),
                'v4_compat': ip.is_ipv4_compat(),
                'v4_mapped': ip.is_ipv4_mapped(),
            }
        }

        return cls(**ret)

class IP(netaddr.IPNetwork, t.Mapping):
    def to_dict(self) -> dict:
        return dict(self.short)
    
    def contains(self, *others, match: ModeMatch | str = ModeMatch.ANY):
        match = ModeMatch.make(match)
        
        for other in others:
            res = match.early(other in self)
            if res != None:
                return res
        
        return match.final()

    @property
    def short(self) -> IPShort:
        return IPShort.make(self)
    
    @property
    def single_prefixlen(self) -> int:
        return 32 if self.version == 4 else 128

    @property
    def single(self) -> te.Self:
        return self.make(f'{str(self.ip)}/{str(self.single_prefixlen)}')
    
    @classmethod
    def make(cls, data: t.Any, /) -> te.Self:
        if isinstance(data, IP):
            return data if type(data) is cls else cls(data)
        
        return cls(data)