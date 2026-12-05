import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import agent

class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=str(Path(self.tmp.name)/'test.db'); agent.init(self.path)
        self.env=patch.dict(os.environ,{'OPENAI_API_KEY':'','OPENAI_MODEL':''}); self.env.start()
    def tearDown(self): self.env.stop(); self.tmp.cleanup()
    def count(self,table):
        with agent.db(self.path) as c: return c.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
    def test_schedule_and_dedup(self):
        agent.add_monitor(self.path,'Robotics',5,now=100)
        self.assertTrue(agent.tick(self.path,agent.demo_news,True,now=100)); self.assertEqual(self.count('articles'),3)
        self.assertFalse(agent.tick(self.path,agent.demo_news,True,now=399))
        self.assertTrue(agent.tick(self.path,agent.demo_news,True,now=400)); self.assertEqual(self.count('articles'),3)
        with agent.db(self.path) as c: self.assertEqual(c.execute('SELECT new_count FROM runs ORDER BY id').fetchall()[1][0],0)
    def test_pause_and_delete(self):
        agent.add_monitor(self.path,'Energy',15,now=0); agent.control(self.path,1,'pause')
        self.assertFalse(agent.tick(self.path,agent.demo_news,True,now=1)); agent.control(self.path,1,'resume')
        agent.tick(self.path,agent.demo_news,True,now=10**10); agent.control(self.path,1,'delete')
        self.assertEqual(self.count('articles'),0); self.assertEqual(self.count('runs'),0)
    def test_error_and_retry(self):
        agent.add_monitor(self.path,'Mars',5,now=0)
        def fail(topic): raise TimeoutError()
        agent.tick(self.path,fail,now=0); self.assertFalse(agent.tick(self.path,agent.demo_news,True,now=299))
        with agent.db(self.path) as c: self.assertIn('Check failed',c.execute('SELECT status FROM monitors').fetchone()[0])
        agent.tick(self.path,agent.demo_news,True,now=300); self.assertEqual(self.count('articles'),3)
    def test_validation(self):
        for topic,interval in [('',5),('a',1),('a'*121,5)]:
            with self.assertRaises(ValueError): agent.add_monitor(self.path,topic,interval)
        agent.add_monitor(self.path,'Climate',5)
        with self.assertRaises(ValueError): agent.add_monitor(self.path,'climate',5)
    def test_feed(self):
        raw=b'<rss><channel><item><title>News &amp; Science</title><source>Publisher</source><link>https://example.com/a</link></item><item><title>Unsafe link</title><link>javascript:alert(1)</link></item></channel></rss>'
        rows=agent.parse_feed(raw); self.assertEqual(rows[0]['title'],'News & Science'); self.assertEqual(rows[1]['url'],'')
        with self.assertRaises(ValueError): agent.parse_feed(b'<!DOCTYPE rss><rss/>')
    def test_persistence(self):
        agent.add_monitor(self.path,'Space',5,now=1); agent.tick(self.path,agent.demo_news,True,now=1); agent.init(self.path)
        self.assertEqual(self.count('articles'),3)

if __name__=='__main__': unittest.main()
