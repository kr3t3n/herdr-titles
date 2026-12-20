import json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import titles as t

class TestTitles(unittest.TestCase):
    def setUp(self):
        self.tab=dict(label='Work',number=1,tab_id='w1:tA')
        self.pane=dict(cwd='/example/Work',pane_id='w1:pA',tab_id='w1:tA',
                       agent_session=dict(agent='codex',value='12345678'))
        self.data=dict(tabs=[self.tab],panes=[self.pane])
    def test_manual(self):
        for prev in (None,dict(label='Old')):
            self.assertIsNone(t.plan(dict(self.tab,label='My label'),self.pane,prev,[]))
    def test_first_then_tenth(self):
        with patch.object(t,'context',return_value=('Chair shopping',['hi'])) as ctx, patch.object(t,'ask',return_value='Herdr tabs') as ask:
            rec=t.plan(self.tab,self.pane,None,['fake'])
            self.tab['label']=rec['label']
            self.assertEqual(rec['label'],'Chair shopping')
            ctx.return_value=('Chair shopping',['title']*9)
            self.assertIsNone(t.plan(self.tab,self.pane,rec,['fake']))
            ask.assert_not_called()
            ctx.return_value=('Chair shopping',['title']*10)
            self.assertEqual(t.plan(self.tab,self.pane,rec,['fake'])['label'],'Herdr tabs')
            ask.assert_called_once()
    def test_keep(self):
        with patch.object(t,'ask',return_value='KEEP'):
            self.assertEqual(t.choose('', ['xyz'],'Original',['a']),'Original')
    def test_private(self):
        with patch.object(t,'ask') as ask:
            self.assertEqual(t.choose('', ['password=abc'],'',['a']),'Private task')
            ask.assert_not_called()
    def test_fallback(self):
        with patch.object(t,'ask',side_effect=[RuntimeError(),'', 'Grok test']) as ask:
            self.assertEqual(t.choose('', ['example'],'',['one','two','three']),'Grok test')
            self.assertEqual([x.args[0] for x in ask.call_args_list],['one','two','three'])
    def test_shell(self):
        self.pane.pop('agent_session')
        self.assertEqual(t.plan(self.tab,self.pane,None,[])['label'],'Work')
    def test_race(self):
        with tempfile.TemporaryDirectory() as d, patch.object(t,'STATE',Path(d)/'state'), patch.object(t,'snapshot',side_effect=[self.data,dict(tabs=[dict(self.tab,label='Manual')],panes=[self.pane])]), patch.object(t,'context',return_value=('Title',[])),patch.object(t,'run') as run:
            t.tick({'checked':t.time.time(),'models':[]})
            run.assert_not_called()
    def test_real_command_format(self):
        with tempfile.TemporaryDirectory() as d, patch.object(t,'STATE',Path(d)/'state'), patch.object(t,'snapshot',return_value=self.data), patch.object(t,'context',return_value=('Title',[])),patch.object(t,'run') as run:
            t.tick({'checked':t.time.time(),'models':[]})
            run.assert_called_once_with(['herdr','tab','rename','w1:tA','Title'])
    def test_history(self):
        with tempfile.TemporaryDirectory() as d, patch.object(t,'home',return_value=Path(d)):
            for a,k,m in [('codex','session_id','text'),('claude','sessionId','display'),('grok','session_id','prompt')]:
                f=Path(d)/('sessions/x/prompt_history.jsonl' if a=='grok' else 'history.jsonl')
                f.parent.mkdir(exist_ok=True,parents=True)
                f.write_text(json.dumps({k:'12345678',m:'some topic'}))
                self.assertEqual(t.context(a,'12345678')[1],['some topic'])
    def test_daily_discovery(self):
        with tempfile.TemporaryDirectory() as d, patch.object(t,'home',return_value=Path(d)),patch.object(t,'run',return_value='You are logged in with grok.com.\n * grok-4.6\n - grok-4.7\n - grok-4.8'):
            self.assertEqual(t.discover(),(['grok-4.7','grok-4.6'],['grok-4.8']))
    def test_greeting(self):
        with patch.object(t,'context',return_value=('', ['Hi!'])):
            self.assertIsNone(t.plan(self.tab,self.pane,None,[]))
