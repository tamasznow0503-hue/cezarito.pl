import unittest
from unittest.mock import patch
import music_agent_provider as p
import music_agent as a
class TestAgent(unittest.TestCase):
    def test_scopes(self):
        supported=['api:v0','credits:spend','download','library:read','library:write','offline_access','profile:read']
        self.assertEqual(p.oauth_scopes({}, {'scopes_supported':supported}),supported[:-1])
        self.assertEqual(p.oauth_scopes({'scopes_supported':supported},{}),supported[:-1])
    def test_standard(self):
        class MockMCP:
            def call(self,name,args):
                if name=='audio-create': return {'clip_ids':['one','two']}
                if name=='audio-wait':
                    assert args['id']=='one'
                    return {'status':'complete'}
                if name=='audio-download':
                    assert args['id']=='one'
                    return {'status':'ok','url':'test-fixture'}
                raise AssertionError(name)
        with patch.object(p,'MCPClient',MockMCP),patch.object(p,'fetch_mp3',return_value=b'test'):
            self.assertEqual(p.generate('test','test','TEST',lambda _:None,required=1),{1:b'test'})
    def test_delivery(self):
        with patch.object(a,'api',return_value={'music_status':'ready'}) as f:
            a.deliver('TEST',{1:b'test'},1)
            f.assert_called_once_with('/api/operator/orders/TEST/tracks/1',b'test',True)
if __name__=='__main__': unittest.main()
