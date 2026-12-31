from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import build as b


class Verification(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root/'out'
        self.out.mkdir()
        self.file = self.root/'google0123456789abcdef.html'
        self.token = ('google-site-verification: '+self.file.name).encode()

    def test_only_exact_original_files(self):
        (self.root/'template.html').write_text('private')
        for ending in (b'',b'\n',b'\r\n'):
            self.file.write_bytes(self.token+ending)
            b.verification_files(self.root,self.out)
            self.assertEqual((self.out/self.file.name).read_bytes(), self.token+ending)
        self.assertEqual(len(list(self.out.iterdir())),1)

    def test_mismatch_and_markup_are_rejected(self):
        for body in [self.token+b'<script>',b'google-site-verification: googleother.html']:
            self.file.write_bytes(body)
            with self.assertRaises(ValueError):
                b.verification_files(self.root,self.out)

    def test_duplicate_browser_filename(self):
        (self.root/'google0123456789abcdef (1).html').write_bytes(self.token)
        with self.assertRaises(ValueError):
            b.verification_files(self.root,self.out)

    def test_no_file_required(self):
        b.verification_files(self.root,self.out)
        self.assertFalse(list(self.out.iterdir()))


class AccessGuides(unittest.TestCase):
    def setUp(self):
        rows = [dict(p, stargazers_count=0, forks_count=0) for p in b.c.seed()]
        self.data = b.package(rows)

    def test_distinct_guide_sources(self):
        for lang in b.LANGUAGES:
            ldap = b.render(self.data,lang,'ldap')
            ssh = b.render(self.data,lang,'ssh')
            self.assertIn('NGRsoftlab/ldapper',ldap)
            self.assertNotIn('NGRsoftlab/rexec',ldap)
            self.assertIn('NGRsoftlab/rexec',ssh)
            self.assertIn('NGRsoftlab/ssh-executor',ssh)
            self.assertNotIn('NGRsoftlab/ldapper',ssh)

    def test_one_missing_project_keeps_other_guide(self):
        self.data['projects'] = [p for p in self.data['projects'] if p['name']!='ldapper']
        keys = b.seo.groups(self.data)
        self.assertIn('ssh',keys)
        self.assertNotIn('ldap',keys)

    def test_old_bookmarks(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            b.publish(self.data,root)
            self.assertNotIn('ldap-ssh/',(root/'sitemap.xml').read_text())
            for info in b.LANGUAGES.values():
                home=info['URL']
                legacy=(root/home.removeprefix(b.BASE_URL)/'topics/ldap-ssh/index.html').read_text()
                self.assertIn('noindex,follow',legacy)
                for key in ('ldap','ssh'):
                    self.assertIn(home+b.seo.suffix(key),legacy)
