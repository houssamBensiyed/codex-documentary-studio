import sys
import unittest

from studio.codex_host import CodexHost, CodexHostError

SERVER = r"""
import json, sys
mode = sys.argv[1]
def send(x): print(json.dumps(x), flush=True)
for line in sys.stdin:
 m = json.loads(line); method = m['method']; p = m.get('params', {})
 if 'id' not in m: continue
 if method == 'initialize': result = {}
 elif method == 'model/list':
  result = {'data': [{'model': p.get('cursor') or 'first'}], 'nextCursor': 'second' if not p.get('cursor') else None}
 elif method == 'thread/start':
  assert p['ephemeral'] and p['developerInstructions'] == 'rules' and p['approvalPolicy'] == 'never'
  result = {'thread': {'id': 't'}, 'model': 'wrong' if mode == 'fallback' else p['model'], 'approvalPolicy': 'never', 'sandbox': {'type': 'readOnly' if p['sandbox'] == 'read-only' else 'workspaceWrite'}}
 elif method == 'turn/start':
  assert p['effort'] == 'high' and p['input'][0]['text'] == 'hi'
  if mode == 'request': send({'id': 999, 'method': 'approval', 'params': {}})
  if mode == 'delegate': send({'method': 'item/started', 'params': {'threadId': 't', 'turnId': 'u', 'item': {'type': 'collabAgentToolCall'}}})
  if mode == 'reroute': send({'method': 'model/rerouted', 'params': {'threadId': 't', 'turnId': 'u'}})
  send({'method': 'item/completed', 'params': {'threadId': 't', 'turnId': 'u', 'item': {'type': 'agentMessage', 'phase': 'final_answer', 'text': 'done'}}})
  send({'method': 'thread/tokenUsage/updated', 'params': {'threadId': 't', 'turnId': 'u', 'tokenUsage': {'last': {'outputTokens': 7}}}})
  send({'method': 'turn/completed', 'params': {'threadId': 't', 'turn': {'id': 'u', 'status': 'failed' if mode == 'fail' else 'completed', 'items': []}}})
  result = {'turn': {'id': 'u'}}
 send({'id': m['id'], 'result': result})
"""


def host(mode="ok"):
    return CodexHost(command=[sys.executable, "-u", "-c", SERVER, mode], timeout=2)


class HostTests(unittest.TestCase):
    def test_models(self):
        with host() as h:
            self.assertEqual([x["model"] for x in h.models()], ["first", "second"])

    def test_run(self):
        with host() as h:
            result = h.run(
                model="m",
                effort="high",
                instructions="rules",
                prompt="hi",
                cwd="/tmp",
                read_only=True,
            )
            self.assertEqual(
                (
                    result["model"],
                    result["thread"],
                    result["turn"],
                    result["text"],
                    result["output_tokens"],
                ),
                ("m", "t", "u", "done", 7),
            )

    def test_fail_closed(self):
        for mode in ["fallback", "reroute", "request", "fail", "delegate"]:
            with self.subTest(mode=mode), host(mode) as h, self.assertRaises(CodexHostError):
                h.run(model="m", effort="high", instructions="rules", prompt="hi", cwd="/tmp")
