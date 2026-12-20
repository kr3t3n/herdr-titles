import json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import titles as t

class TestTitles(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        patcher=patch.object(t,'ROOT',Path(root.name))
        patcher.start()
        self.addCleanup(patcher.stop)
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
            self.assertEqual(rec['label'],'\uf8b2\uf8b3 Chair shopping')
            ctx.return_value=('Chair shopping',['title']*9)
            self.assertIsNone(t.plan(self.tab,self.pane,rec,['fake']))
            ask.assert_not_called()
            ctx.return_value=('Chair shopping',['title']*10)
            self.assertEqual(t.plan(self.tab,self.pane,rec,['fake'])['label'],'\uf8b2\uf8b3 Herdr tabs')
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
            run.assert_called_once_with(['herdr','tab','rename','w1:tA','\uf8b2\uf8b3 Title'])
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
            self.assertEqual(t.plan(self.tab,self.pane,None,[])["label"], t.prefix("codex")+"Work")
    def test_agent_icons(self):
        for name,icon in [('Pi','\ue901'),('OpenCode','\ue902'),('Grok','\ue904'),
                          ('Claude Code','\uf8b0\uf8b1'),('Codex','\uf8b2\uf8b3'),('Cursor','\ue90d')]:
            p=dict(agent=name,terminal_title_stripped='Topic')
            rec=t.plan(self.tab,p,None,[])
            self.assertTrue(rec['label'].startswith(icon+' '))
            self.assertIsNone(t.plan(dict(self.tab,label=rec['label']),p,rec,[]))
    def test_stop_and_switch(self):
        rec=t.plan(self.tab,dict(agent='pi'),None,[])
        win=dict(self.tab,label=rec['label'])
        nxt=t.plan(win,dict(agent='opencode',terminal_title_stripped='Example'),rec,[])
        self.assertEqual(nxt['label'],'\ue902 Example')
        shell=t.plan(dict(win,label=nxt['label']),dict(cwd='/project'),nxt,[])
        self.assertEqual(shell['label'],'project')
    def test_manual_after_prefix(self):
        rec=t.plan(self.tab,dict(agent='pi'),None,[])
        self.assertIsNone(t.plan(dict(self.tab,label='Pinned'),dict(agent='pi'),rec,[]))
    def test_split(self):
        self.data['panes']=[dict(tab_id='w1:tA',focused=True),dict(tab_id='w1:tA',display_agent='Pi')]
        self.assertEqual(t.agent_name(next(t.tabs(self.data))[1]),'pi')
    def test_migrate_existing_title(self):
        old=dict(label='Existing topic',sid='12345678',next=10,native=True)
        with patch.object(t,'context',return_value=('Existing topic',['hi'])):
            rec=t.plan(dict(self.tab,label=old['label']),self.pane,old,[])
            self.assertEqual(rec['label'],'\uf8b2\uf8b3 Existing topic')
    def test_replace_old_brand_glyphs(self):
        for agent,prior,mark in [('claude','\ue90e ','\uf8b0\uf8b1 '),('codex','\ue905 ','\uf8b2\uf8b3 ')]:
            old=dict(label=prior+'My task',prefix=prior,agent=agent,sid='12345678',next=10,native=True)
            pane=dict(self.pane,agent_session=dict(agent=agent,value='12345678'))
            with patch.object(t,'context',return_value=('My task',['hello'])), patch.object(t,'ask') as ask:
                updated=t.plan(dict(self.tab,label=old['label']),pane,old,[])
                self.assertEqual(updated['label'],mark+'My task')
                self.assertIsNone(t.plan(dict(self.tab,label=updated['label']),pane,updated,[]))
                ask.assert_not_called()

    def test_font_checksum_and_mapping(self):
        import icon_font
        self.assertEqual(icon_font.checksum(icon_font.build()),0xb1b0afba)
        self.assertEqual(icon_font.pair(0)+icon_font.pair(1),
                         ''.join(chr(icon_font.FIRST+i) for i in range(4)))
    def test_plain_switch_preserves_title(self):
        initial=t.plan(self.tab,dict(agent='codex'),None,[])
        (t.ROOT/'plain').touch()
        plain=t.plan(dict(self.tab,label=initial['label']),dict(agent='codex'),initial,[])
        self.assertEqual(plain['label'],'[Codex] Work')
        (t.ROOT/'plain').unlink()
        restored=t.plan(dict(self.tab,label=plain['label']),dict(agent='codex'),plain,[])
        self.assertEqual(restored['label'],initial['label'])
    def test_all_svg_pairs(self):
        import icon_font as font
        pairs=list(font.artwork())
        self.assertEqual(len(pairs),len(font.AGENTS))
        for name,halves in zip(font.AGENTS,pairs):
            if name in ('codex','grok','pi','opencode','claude'):
                self.assertTrue(all(halves),name)
            for paths in halves:
                for contour in paths:
                    for x,y in contour:
                        self.assertTrue(0<=x<=8 and 0<=y<=14,(name,x,y))
        self.assertEqual(len(set(''.join(font.pair(i) for i in range(len(pairs))))),len(pairs)*2)

    def test_upgrade_saved_prefix(self):
        import icon_font
        for index,agent in enumerate(icon_font.AGENTS[:5]):
            previous=t.prefix(agent)
            rec=dict(label=previous+'My tab',prefix=previous,agent=agent,sid='',next=0)
            with patch.dict(t.ICONS,{agent:icon_font.pair(index)}):
                result=t.plan(dict(self.tab,label=rec['label']),dict(agent=agent),rec,[])
                self.assertEqual(result['label'],icon_font.pair(index)+' My tab')
