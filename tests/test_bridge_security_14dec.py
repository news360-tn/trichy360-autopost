"""owner 14 Dec: bridge (apps_script/Code.gs) security - key in the body or the URL, compared in constant time; no HtmlService page
(google.script.run would let any visitor run the owner's functions); the Instagram token only for a plain page name; Cloudinary
account from Script properties with the old values as fallback. Runs the real Code.gs in node with stand-ins for Google."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GS = ROOT / "apps_script" / "Code.gs"

HARNESS = r"""
const fs = require('fs'), vm = require('vm'), crypto = require('crypto');
const KEY = 'k'.repeat(32);
const props = {BRIDGE_KEY: KEY, IG_TOKEN_MYPAGE: 'ig-token'};
const signed = b => b > 127 ? b - 256 : b;      // Apps Script gives signed bytes
const ctx = {
  PropertiesService: {getScriptProperties: () => ({getProperty: k => (k in props ? props[k] : null), setProperty: (k, v) => { props[k] = String(v); }})},
  Utilities: {computeDigest: (a, s) => Array.from(crypto.createHash('sha256').update(String(s), 'utf8').digest()).map(signed),
              DigestAlgorithm: {SHA_256: 'sha256'}, Charset: {UTF_8: 'utf8'}, formatDate: () => '14 Dec 2026, 10:00'},
  ContentService: {MimeType: {JSON: 'json', TEXT: 'text'}, createTextOutput: t => ({t, setMimeType(m) { this.mime = m; return this; }})},
  LockService: {getScriptLock: () => ({waitLock() {}, releaseLock() {}})},
  console,
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
let got = null;
ctx.repost_ = b => { got = b; return {ok: true}; };
const out = {};
const J = o => JSON.parse(o.t);
out.get_query_key = J(ctx.doGet({parameter: {key: KEY, action: 'ping'}})).ok;
out.get_wrong_key = J(ctx.doGet({parameter: {key: KEY.slice(0, -1) + 'x', action: 'ping'}})).error;
out.get_no_key = J(ctx.doGet({parameter: {action: 'ping'}})).error;
out.get_prefix_key = J(ctx.doGet({parameter: {key: KEY.slice(0, 10), action: 'ping'}})).error;
out.post_body_key = J(ctx.doPost({parameter: {}, postData: {contents: JSON.stringify({action: 'repost', key: KEY, ids: ['RN-1']})}})).ok;
out.post_body_key_passed_on = got && ('key' in got);
out.post_body_ids = got && got.ids;
got = null;
out.post_query_key = J(ctx.doPost({parameter: {key: KEY}, postData: {contents: JSON.stringify({action: 'repost', ids: []})}})).ok;
out.post_wrong_body_key = J(ctx.doPost({parameter: {}, postData: {contents: JSON.stringify({action: 'repost', key: 'nope'})}})).error;
out.post_not_json = J(ctx.doPost({parameter: {}, postData: {contents: 'x'}})).error;
out.no_bridge_key_set = (() => { const k = props.BRIDGE_KEY; delete props.BRIDGE_KEY; const r = J(ctx.doGet({parameter: {key: '', action: 'ping'}})).error; props.BRIDGE_KEY = k; return r; })();
out.token_ok = J(ctx.doGet({parameter: {key: KEY, action: 'token', page: 'mypage'}})).token;
out.token_bad = J(ctx.doGet({parameter: {key: KEY, action: 'token', page: 'mypage/../x'}})).error;
out.token_empty = J(ctx.doGet({parameter: {key: KEY, action: 'token', page: ''}})).error;
out.cloud_fallback = [ctx.cloudName_(), ctx.uploadPreset_()];
props.CLOUDINARY_CLOUD = 'newcloud'; props.CLOUDINARY_PRESET = 'newpreset';
out.cloud_props = [ctx.cloudName_(), ctx.uploadPreset_()];
out.CLOUD_NAME = ctx.CLOUD_NAME; out.UPLOAD_PRESET = ctx.UPLOAD_PRESET;
if (typeof ctx.pickPage_ === 'function') {
  const p = ctx.doGet({parameter: {action: 'pick'}});      // no key: the old e-mail link - plain text (HtmlService is not even defined here)
  out.pick = {mime: p.mime, text: p.t};
}
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class BridgeKeyAndPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", HARNESS, str(GS)], capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            raise AssertionError(p.stderr[-2000:])
        cls.o = json.loads(p.stdout)

    def test_key_in_url_still_works_for_the_current_callers(self):
        self.assertTrue(self.o["get_query_key"])
        self.assertTrue(self.o["post_query_key"])

    def test_key_in_post_body_works_and_is_not_passed_on(self):
        self.assertTrue(self.o["post_body_key"])
        self.assertFalse(self.o["post_body_key_passed_on"])
        self.assertEqual(["RN-1"], self.o["post_body_ids"])

    def test_wrong_missing_or_partial_key_refused(self):
        for k in ("get_wrong_key", "get_no_key", "get_prefix_key", "post_wrong_body_key", "post_not_json", "no_bridge_key_set"):
            self.assertEqual("unauthorized", self.o[k], k)

    def test_token_only_for_a_plain_page_name(self):
        self.assertEqual("ig-token", self.o["token_ok"])
        self.assertIn("bad page", self.o["token_bad"])
        self.assertIn("bad page", self.o["token_empty"])

    def test_cloudinary_from_script_properties_with_fallback(self):
        self.assertEqual([self.o["CLOUD_NAME"], self.o["UPLOAD_PRESET"]], self.o["cloud_fallback"])
        self.assertEqual(["newcloud", "newpreset"], self.o["cloud_props"])

    def test_old_pick_link_gets_plain_text(self):
        if "pick" not in self.o:
            self.skipTest("this bridge has no pick page")
        self.assertEqual("text", self.o["pick"]["mime"])
        self.assertIn("Google Form", self.o["pick"]["text"])


class BridgeSource(unittest.TestCase):
    gs = GS.read_text(encoding="utf-8")

    def test_no_htmlservice_page(self):
        # any HtmlService page lets a visitor call setup / processReplies / reprocessRecent / refreshTokens ... as the owner
        self.assertNotIn("HtmlService.create", self.gs)
        self.assertNotIn("function submitPicks", self.gs)

    def test_constant_time_compare(self):
        auth = self.gs.split("function authorized_(")[1].split("\nfunction ")[0]
        self.assertNotIn("=== key", auth)
        self.assertIn("keyEq_(", auth)
        self.assertIn("diff |=", self.gs.split("function keyEq_(")[1].split("\nfunction ")[0])

    def test_uploads_use_the_property_helpers(self):
        self.assertNotIn("+ CLOUD_NAME +", self.gs)
        self.assertNotIn("upload_preset: UPLOAD_PRESET", self.gs)
        self.assertEqual(2, self.gs.count("cloudName_() +"))

    def test_triggers_keep_their_function_names(self):
        for fn in ("refreshTokens", "processReplies", "commentPoll"):
            self.assertIn("function %s()" % fn, self.gs)
            self.assertIn("newTrigger('%s')" % fn, self.gs)


if __name__ == "__main__":
    unittest.main()
