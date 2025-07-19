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
# from ansible_collections.aybarsm.helper.plugins.test.data import TestModule as AybarsmTestData
# from ansible_collections.aybarsm.helper.plugins.test.validate import TestModule as AybarsmTestValidate

class Jinja:
    def __init__(self):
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
        # self.e.tests.update(AybarsmTestData().tests())
        # self.e.tests.update(AybarsmTestValidate().tests())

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