from __future__ import annotations
import jinja2
from ansible.errors import AnsiblePluginError
from ansible_collections.ansible.builtin.plugins.filter.core import FilterModule as AnsibleFilterCore
from ansible_collections.ansible.builtin.plugins.filter.encryption import FilterModule as AnsibleFilterEncryption
from ansible_collections.ansible.builtin.plugins.filter.mathstuff import FilterModule as AnsibleFilterMathstuff
from ansible_collections.ansible.builtin.plugins.filter.urls import FilterModule as AnsibleFilterUrls
from ansible_collections.ansible.builtin.plugins.filter.urls import FilterModule as AnsibleFilterUrlsplit
from ansible_collections.ansible.builtin.plugins.test.core import TestModule as AnsibleTestCore
from ansible_collections.ansible.builtin.plugins.test.files import TestModule as AnsibleTestFiles
from ansible_collections.ansible.builtin.plugins.test.mathstuff import TestModule as AnsibleTestMathstuff
from ansible_collections.ansible.builtin.plugins.test.uri import TestModule as AnsibleTestUri
from ansible_collections.ansible.utils.plugins.test.in_any_network import TestModule as AnsibleUtilsTestInAnyNetwork
from ansible_collections.ansible.utils.plugins.test.in_network import TestModule as AnsibleUtilsTestInNetwork
from ansible_collections.ansible.utils.plugins.test.in_one_network import TestModule as AnsibleUtilsTestInOneNetwork
from ansible_collections.ansible.utils.plugins.test.ip import TestModule as AnsibleUtilsTestIp
from ansible_collections.ansible.utils.plugins.test.ip_address import TestModule as AnsibleUtilsTestIpAddress
from ansible_collections.ansible.utils.plugins.test.ipv4 import TestModule as AnsibleUtilsTestIpv4
from ansible_collections.ansible.utils.plugins.test.ipv4_address import TestModule as AnsibleUtilsTestIpv4Address
from ansible_collections.ansible.utils.plugins.test.ipv4_hostmask import TestModule as AnsibleUtilsTestIpv4Hostmask
from ansible_collections.ansible.utils.plugins.test.ipv4_netmask import TestModule as AnsibleUtilsTestIpv4Netmask
from ansible_collections.ansible.utils.plugins.test.ipv6 import TestModule as AnsibleUtilsTestIpv6
from ansible_collections.ansible.utils.plugins.test.ipv6_address import TestModule as AnsibleUtilsTestIpv6Address
from ansible_collections.ansible.utils.plugins.test.ipv6_ipv4_mapped import TestModule as AnsibleUtilsTestIpv6Ipv4Mapped
from ansible_collections.ansible.utils.plugins.test.ipv6_sixtofour import TestModule as AnsibleUtilsTestIpv6SixToFour
from ansible_collections.ansible.utils.plugins.test.ipv6_teredo import TestModule as AnsibleUtilsTestIpv6Teredo
from ansible_collections.ansible.utils.plugins.test.loopback import TestModule as AnsibleUtilsTestLoopback
from ansible_collections.ansible.utils.plugins.test.mac import TestModule as AnsibleUtilsTestMac
from ansible_collections.ansible.utils.plugins.test.multicast import TestModule as AnsibleUtilsTestMulticast
from ansible_collections.ansible.utils.plugins.test.private import TestModule as AnsibleUtilsTestPrivate
from ansible_collections.ansible.utils.plugins.test.public import TestModule as AnsibleUtilsTestPublic
from ansible_collections.ansible.utils.plugins.test.reserved import TestModule as AnsibleUtilsTestReserved
from ansible_collections.ansible.utils.plugins.test.resolvable import TestModule as AnsibleUtilsTestResolvable
from ansible_collections.ansible.utils.plugins.test.subnet_of import TestModule as AnsibleUtilsTestSubnetOf
from ansible_collections.ansible.utils.plugins.test.supernet_of import TestModule as AnsibleUtilsTestSupernetOf
from ansible_collections.ansible.utils.plugins.test.unspecified import TestModule as AnsibleUtilsTestUnspecified
from ansible_collections.ansible.utils.plugins.test.validate import TestModule as AnsibleUtilsTestValidate
from ansible_collections.ansible.utils.plugins.filter.cidr_merge import FilterModule as AnsibleUtilsFilterCidrMerge
from ansible_collections.ansible.utils.plugins.filter.consolidate import FilterModule as AnsibleUtilsFilterXonsolidate
from ansible_collections.ansible.utils.plugins.filter.fact_diff import FilterModule as AnsibleUtilsFilterFfactDiff
from ansible_collections.ansible.utils.plugins.filter.from_xml import FilterModule as AnsibleUtilsFilterFromXml
from ansible_collections.ansible.utils.plugins.filter.get_path import FilterModule as AnsibleUtilsFilterGetPath
from ansible_collections.ansible.utils.plugins.filter.hwaddr import FilterModule as AnsibleUtilsFilterHwaddr
from ansible_collections.ansible.utils.plugins.filter.index_of import FilterModule as AnsibleUtilsFilterIndexOf
from ansible_collections.ansible.utils.plugins.filter.ip4_hex import FilterModule as AnsibleUtilsFilterIp4Hex
from ansible_collections.ansible.utils.plugins.filter.ipaddr import FilterModule as AnsibleUtilsFilterIpaddr
from ansible_collections.ansible.utils.plugins.filter.ipcut import FilterModule as AnsibleUtilsFilterIpcut
from ansible_collections.ansible.utils.plugins.filter.ipmath import FilterModule as AnsibleUtilsFilterIpmath
from ansible_collections.ansible.utils.plugins.filter.ipsubnet import FilterModule as AnsibleUtilsFilterIpsubnet
from ansible_collections.ansible.utils.plugins.filter.ipv4 import FilterModule as AnsibleUtilsFilterIpv4
from ansible_collections.ansible.utils.plugins.filter.ipv6 import FilterModule as AnsibleUtilsFilterIpv6
from ansible_collections.ansible.utils.plugins.filter.ipv6form import FilterModule as AnsibleUtilsFilterIpv6form
from ansible_collections.ansible.utils.plugins.filter.ipwrap import FilterModule as AnsibleUtilsFilterIpwrap
from ansible_collections.ansible.utils.plugins.filter.keep_keys import FilterModule as AnsibleUtilsFilterKeepKeys
from ansible_collections.ansible.utils.plugins.filter.macaddr import FilterModule as AnsibleUtilsFilterMacaddr
from ansible_collections.ansible.utils.plugins.filter.network_in_network import FilterModule as AnsibleUtilsFilterNetworkInNetwork
from ansible_collections.ansible.utils.plugins.filter.network_in_usable import FilterModule as AnsibleUtilsFilterNetworkInUsable
from ansible_collections.ansible.utils.plugins.filter.next_nth_usable import FilterModule as AnsibleUtilsFilterNextNthUsable
from ansible_collections.ansible.utils.plugins.filter.nthhost import FilterModule as AnsibleUtilsFilterNthhost
from ansible_collections.ansible.utils.plugins.filter.param_list_compare import FilterModule as AnsibleUtilsFilterParamListCompare
from ansible_collections.ansible.utils.plugins.filter.previous_nth_usable import FilterModule as AnsibleUtilsFilterPreviousNthUsable
from ansible_collections.ansible.utils.plugins.filter.reduce_on_network import FilterModule as AnsibleUtilsFilterReduceOnNetwork
from ansible_collections.ansible.utils.plugins.filter.remove_keys import FilterModule as AnsibleUtilsFilterRemoveKeys
from ansible_collections.ansible.utils.plugins.filter.replace_keys import FilterModule as AnsibleUtilsFilterReplaceKeys
from ansible_collections.ansible.utils.plugins.filter.slaac import FilterModule as AnsibleUtilsFilterSlaac
from ansible_collections.ansible.utils.plugins.filter.to_paths import FilterModule as AnsibleUtilsFilterToPaths
from ansible_collections.ansible.utils.plugins.filter.to_xml import FilterModule as AnsibleUtilsFilterToXml
from ansible_collections.ansible.utils.plugins.filter.usable_range import FilterModule as AnsibleUtilsFilterUsableRange
from ansible_collections.ansible.utils.plugins.filter.validate import FilterModule as AnsibleUtilsFilterValidate
# from ansible_collections.aybarsm.all.plugins.test.data import TestModule as AybarsmTestData
# from ansible_collections.aybarsm.all.plugins.test.validate import TestModule as AybarsmTestValidate
# from ansible_collections.aybarsm.all.plugins.test.ip import TestModule as AybarsmTestIp
# from ansible_collections.aybarsm.all.plugins.test.str import TestModule as AybarsmTestStr

class Jinja:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Jinja, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self.e = jinja2.Environment()
        self.e.filters.update(AnsibleFilterCore().filters())
        self.e.filters.update(AnsibleFilterEncryption().filters())
        self.e.filters.update(AnsibleFilterMathstuff().filters())
        self.e.filters.update(AnsibleFilterUrls().filters())
        self.e.filters.update(AnsibleFilterUrlsplit().filters())
        self.e.tests.update(AnsibleTestCore().tests())
        self.e.tests.update(AnsibleTestFiles().tests())
        self.e.tests.update(AnsibleTestMathstuff().tests())
        self.e.tests.update(AnsibleTestUri().tests())
        self.e.tests.update(AnsibleUtilsTestInAnyNetwork().tests())
        self.e.tests.update(AnsibleUtilsTestInNetwork().tests())
        self.e.tests.update(AnsibleUtilsTestInOneNetwork().tests())
        self.e.tests.update(AnsibleUtilsTestIp().tests())
        self.e.tests.update(AnsibleUtilsTestIpAddress().tests())
        self.e.tests.update(AnsibleUtilsTestIpv4().tests())
        self.e.tests.update(AnsibleUtilsTestIpv4Address().tests())
        self.e.tests.update(AnsibleUtilsTestIpv4Hostmask().tests())
        self.e.tests.update(AnsibleUtilsTestIpv4Netmask().tests())
        self.e.tests.update(AnsibleUtilsTestIpv6().tests())
        self.e.tests.update(AnsibleUtilsTestIpv6Address().tests())
        self.e.tests.update(AnsibleUtilsTestIpv6Ipv4Mapped().tests())
        self.e.tests.update(AnsibleUtilsTestIpv6SixToFour().tests())
        self.e.tests.update(AnsibleUtilsTestIpv6Teredo().tests())
        self.e.tests.update(AnsibleUtilsTestLoopback().tests())
        self.e.tests.update(AnsibleUtilsTestMac().tests())
        self.e.tests.update(AnsibleUtilsTestMulticast().tests())
        self.e.tests.update(AnsibleUtilsTestPrivate().tests())
        self.e.tests.update(AnsibleUtilsTestPublic().tests())
        self.e.tests.update(AnsibleUtilsTestReserved().tests())
        self.e.tests.update(AnsibleUtilsTestResolvable().tests())
        self.e.tests.update(AnsibleUtilsTestSubnetOf().tests())
        self.e.tests.update(AnsibleUtilsTestSupernetOf().tests())
        self.e.tests.update(AnsibleUtilsTestUnspecified().tests())
        self.e.tests.update(AnsibleUtilsTestValidate().tests())
        self.e.filters.update(AnsibleUtilsFilterCidrMerge().filters())
        self.e.filters.update(AnsibleUtilsFilterXonsolidate().filters())
        self.e.filters.update(AnsibleUtilsFilterFfactDiff().filters())
        self.e.filters.update(AnsibleUtilsFilterFromXml().filters())
        self.e.filters.update(AnsibleUtilsFilterGetPath().filters())
        self.e.filters.update(AnsibleUtilsFilterHwaddr().filters())
        self.e.filters.update(AnsibleUtilsFilterIndexOf().filters())
        self.e.filters.update(AnsibleUtilsFilterIp4Hex().filters())
        self.e.filters.update(AnsibleUtilsFilterIpaddr().filters())
        self.e.filters.update(AnsibleUtilsFilterIpcut().filters())
        self.e.filters.update(AnsibleUtilsFilterIpmath().filters())
        self.e.filters.update(AnsibleUtilsFilterIpsubnet().filters())
        self.e.filters.update(AnsibleUtilsFilterIpv4().filters())
        self.e.filters.update(AnsibleUtilsFilterIpv6().filters())
        self.e.filters.update(AnsibleUtilsFilterIpv6form().filters())
        self.e.filters.update(AnsibleUtilsFilterIpwrap().filters())
        self.e.filters.update(AnsibleUtilsFilterKeepKeys().filters())
        self.e.filters.update(AnsibleUtilsFilterMacaddr().filters())
        self.e.filters.update(AnsibleUtilsFilterNetworkInNetwork().filters())
        self.e.filters.update(AnsibleUtilsFilterNetworkInUsable().filters())
        self.e.filters.update(AnsibleUtilsFilterNextNthUsable().filters())
        self.e.filters.update(AnsibleUtilsFilterNthhost().filters())
        self.e.filters.update(AnsibleUtilsFilterParamListCompare().filters())
        self.e.filters.update(AnsibleUtilsFilterPreviousNthUsable().filters())
        self.e.filters.update(AnsibleUtilsFilterReduceOnNetwork().filters())
        self.e.filters.update(AnsibleUtilsFilterRemoveKeys().filters())
        self.e.filters.update(AnsibleUtilsFilterReplaceKeys().filters())
        self.e.filters.update(AnsibleUtilsFilterSlaac().filters())
        self.e.filters.update(AnsibleUtilsFilterToPaths().filters())
        self.e.filters.update(AnsibleUtilsFilterToXml().filters())
        self.e.filters.update(AnsibleUtilsFilterUsableRange().filters())
        self.e.filters.update(AnsibleUtilsFilterValidate().filters())
        # self.e.tests.update(AybarsmTestData().tests())
        # self.e.tests.update(AybarsmTestValidate().tests())
        # self.e.tests.update(AybarsmTestIp().tests())
        # self.e.tests.update(AybarsmTestStr().tests())

    def validateTest(self, test):
        if not self.testExists(test):
            raise AnsiblePluginError(f"aybarsm::helper::tools::jinja - Test {test} does not exist.")

    def testExists(self, test):
        return test in self.e.tests
    
    def validateFilter(self, filter):
        if not self.filterExists(filter):
            raise AnsiblePluginError(f"aybarsm::helper::tools::jinja - Filter {filter} does not exist.")

    def filterExists(self, filter):
        return filter in self.e.filters
    
    def test(self, test, *args, **kwargs):
        self.validateTest(test)
        return self.e.tests[test](*args, **kwargs)
    
    def filter(self, filter, *args, **kwargs):
        # self.validateFilter(filter)
        return self.e.filters[filter](*args, **kwargs)
    
    def testDynamic(self, *args, **kwargs):
        test = None
        argsFn = list(args)
        kwargsFn = kwargs.copy()

        for idx, chkTest in enumerate(argsFn):
            if isinstance(chkTest, str) and self.testExists(chkTest):
                test = chkTest
                del argsFn[idx]
        
        if not test and kwargsFn.get('test') and isinstance(kwargsFn.get('test'), str) and kwargsFn.get('test') != '' and self.testExists(kwargsFn.get('test')):
            test = kwargsFn.get('test')
            del kwargsFn['test']
        
        if not test:
            raise AnsiblePluginError(f"jinja.testDynamic - Test not found.")

        return self.e.tests[test](*argsFn, **kwargsFn)