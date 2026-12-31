import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import indexnow as m

EN = m.BASE+'en/'
TOPIC = m.BASE+'topics/ldap-directory/'
START = {m.BASE:'1'*64,EN:'2'*64}


class Notifications(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root/'history.json'
        self.output = self.root/'output'
        env=patch.dict(os.environ,GITHUB_OUTPUT=str(self.output),GITHUB_STEP_SUMMARY='')
        env.start()
        self.addCleanup(env.stop)
        silent=patch.object(m,'report')
        silent.start()
        self.addCleanup(silent.stop)

    def test_baseline(self):
        with patch.object(m,'snapshot',return_value=START), patch.object(m,'notify') as send:
            m.run(self.state,send=True)
            self.assertEqual(self.output.read_text().strip(),'save_state=yes')
            self.output.unlink()
            m.run(self.state,send=True)
            self.assertFalse(self.output.exists())
            send.assert_not_called()
            self.assertEqual(json.loads(self.state.read_text()), START)

    def test_public_key(self):
        m.publish_key(self.root)
        self.assertRegex(m.KEY,'^[a-zA-Z0-9-]{8,128}$')
        self.assertEqual((self.root/(m.KEY+'.txt')).read_bytes(),m.KEY.encode())

    def test_key_mismatch(self):
        with self.assertRaises(ValueError):
            m.snapshot(lambda url:b'not the key')

    def test_changes(self):
        self.assertEqual(m.plan(START,{**START,TOPIC:'f'*64}),[TOPIC])
        self.assertEqual(m.plan({**START,TOPIC:'f'*64},START),[TOPIC])
        self.assertEqual(m.plan(START,{**START,EN:'e'*64}),[EN])

    def test_scope(self):
        for bad in ['https://example.com/',m.BASE+'../other/',m.BASE+'?lang=ru',
                    m.BASE+'google123.html',m.BASE+'topics/x/?a=1',m.BASE+'sitemap.xml']:
            with self.assertRaises(ValueError):
                m.plan(START,{**START,bad:'a'*64})
            with self.assertRaises(ValueError):
                m.notify([bad])

    def test_preview_never_writes_or_sends(self):
        self.state.write_text(json.dumps(START))
        with patch.object(m,'snapshot',return_value={**START,EN:'e'*64}),patch.object(m,'notify') as send:
            m.run(self.state)
            send.assert_not_called()
            self.assertEqual(json.loads(self.state.read_text()),START)

    def test_status_codes_and_payload(self):
        for code in (200,202):
            with patch.object(m,'request',return_value=(code,b'')) as req:
                self.assertEqual(m.notify([TOPIC]),code)
                end, raw = req.call_args.args
                self.assertEqual(end,'https://yandex.com/indexnow')
                self.assertEqual(json.loads(raw),dict(host=m.HOST,key=m.KEY,
                                 keyLocation=m.BASE+m.KEY_FILE,urlList=[TOPIC]))

    def test_429_retains_state(self):
        self.state.write_text(json.dumps(START))
        failure = HTTPError(m.ENDPOINT,429,'rate limited',None,None)
        with patch.object(m,'snapshot',return_value={**START,EN:'e'*64}),patch.object(m,'request',side_effect=failure):
            with self.assertRaises(HTTPError):
                m.run(self.state,send=True)
        self.assertEqual(json.loads(self.state.read_text()),START)
        self.assertFalse(self.output.exists())

    def test_removal_requires_confirmed_404_or_410(self):
        for code in (404,410):
            with patch.object(m,'request',side_effect=HTTPError(TOPIC,code,'',None,None)):
                m.confirm_removed(TOPIC)
        with patch.object(m,'request',return_value=(200,b'found')),self.assertRaises(ValueError):
            m.confirm_removed(TOPIC)

    def test_text_changes_but_card_order_and_scripts_do_not(self):
        def sample(names,script):
            items=''.join(f'<article class="card static"><h3>{name}</h3></article>' for name in names)
            return (f'<link rel="canonical" href="{EN}"><main><h1>Catalog</h1>{items}</main>'
                    f'<script>{script}</script>').encode()
        before=m.digest(EN,sample('AB','foo'))
        self.assertEqual(before,m.digest(EN,sample('BA','bar')))
        self.assertNotEqual(before,m.digest(EN,sample('AC','foo')))
        with self.assertRaises(ValueError):
            m.digest(m.BASE,sample('AB','foo'))
