"""Run with the installed Rei Python. Never alter system settings or record a microphone."""
import asyncio
import gzip
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/rei'))
import assistant as a
import brain
import intent
import apps
import vision
import voice
import windows as win

models=Path(os.environ['LOCALAPPDATA'])/'MAGI Control Centre/Rei-v1'
brain.ROOT=voice.ROOT=vision.ROOT=models

class Tests(unittest.TestCase):
    def test_phrases(self):
        for text,expected in [
            ('Hey Rei, switch to Evangelion mode.','theme'),('switch to clean mode','theme'),
            ("what's this error on my screen?",'screen'),("summarize what I'm looking at",'screen'),
            ('Please read my screen','screen'),('Do not read my screen','ask'),
            ('how do I lock my PC and turn down audio?','ask'),('turn down Chrome','volume'),
            ('mute audio','volume'),('set volume to 40%','volume'),('dim the screen','brightness'),
            ('pause music','media'),('skip track','media'),('what song is playing?','media'),
            ('set brightness to 45%','brightness'),('open File Explorer','open'),
            ('open Downloads','open'),('open Spotify','open'),('switch Windows to dark mode','windows'),
            ('search my files for what I just copied','clipboard'),('find travel budget','search'),
            ('snap active window left','snap'),('clear my screen','desktop'),('lock PC','lock'),
            ('close heavy background processes','close'),('focus mode','routine'),
            ('gaming mode','routine'),('night mode','routine'),('restore settings','restore'),
            ('set a 15 minute timer','timer'),('what is a transistor?','ask'),('clear temp cache','scan')]:
            with self.subTest(text=text):self.assertEqual(intent.plan(text)[0][0],expected)
        self.assertEqual(intent.plan('set volume to 40% and then turn down Chrome'),
            [('volume',{'app':'','value':40}),('volume',{'app':'chrome','value':'-10'})])
        self.assertEqual(intent.plan('search my files for travel budget'),[('search','travel budget')])
        self.assertEqual(intent.plan('please open Downloads and play music'),[('open','downloads'),('media','play')])
        self.assertEqual(intent.plan('search for cats and open Spotify'),[('search','cats and open spotify')])

    def test_hook(self):
        callback=Mock()
        shortcut=a.Hotkey(callback,lambda:True)
        shortcut.start()
        try:self.assertTrue(shortcut.listener.is_alive())
        finally:
            shortcut.listener.stop()
            shortcut.listener.join(timeout=2)
        shortcut.listener=Mock()
        for code in (260,260,261):shortcut.event(code,Obj(vkCode=32))
        shortcut.event(260,Obj(vkCode=9))
        callback.assert_called_once()
        self.assertEqual(shortcut.listener.suppress_event.call_count,3)

    def test_media(self):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as manager
        from unittest.mock import AsyncMock
        session=Obj(try_pause_async=AsyncMock(return_value=True),
                    try_skip_next_async=AsyncMock(return_value=True),
                    try_get_media_properties_async=AsyncMock(return_value=Obj(title='Rain',artist='Rei')))
        service=Obj(request_async=AsyncMock(return_value=Obj(get_current_session=lambda:session)))
        with patch('winrt.windows.media.control.GlobalSystemMediaTransportControlsSessionManager',service):
            self.assertEqual(win.run('media','pause'),'Paused.')
            self.assertEqual(win.run('media','skip'),'Next track.')
            self.assertEqual(win.run('media','title'),'Rain by Rei')

    def test_volume(self):
        from pycaw.pycaw import AudioUtilities
        endpoint=Mock()
        endpoint.GetMasterVolumeLevelScalar.return_value=.7
        chrome=Mock()
        chrome.Process.name.return_value='chrome.exe'
        chrome.SimpleAudioVolume.GetMasterVolume.return_value=.5
        with patch.object(AudioUtilities,'GetSpeakers',return_value=Obj(EndpointVolume=endpoint)),\
             patch.object(AudioUtilities,'GetAllSessions',return_value=[chrome]):
            for text in ['mute audio','set volume to 40%','turn down Chrome']:win.run(*intent.plan(text)[0])
        endpoint.SetMute.assert_called_once_with(True,None)
        endpoint.SetMasterVolumeLevelScalar.assert_called_once_with(.4,None)
        chrome.SimpleAudioVolume.SetMasterVolume.assert_called_once_with(.4,None)

    def test_controls(self):
        import screen_brightness_control as display
        with patch.object(display,'get_brightness',return_value=[9]),patch.object(display,'set_brightness') as setter:
            win.run('brightness','-10')
            setter.assert_called_once_with(5,display=0)
        with patch.object(win,'chord') as chord,patch.multiple(win.win32gui,GetForegroundWindow=lambda:25,
              IsWindow=lambda h:True,IsIconic=lambda h:False,SetForegroundWindow=Mock()):
            win.snap('left',25)
            chord.assert_called_once_with('cmd','left')
        with patch.object(win.os,'startfile') as start:
            win.launch('file explorer')
            self.assertEqual(Path(start.call_args.args[0]).name,'explorer.exe')
        with patch.object(win,'windows',return_value=[dict(id='1',pid=2)]),patch.object(win.win32gui,'PostMessage') as close:
            win.close_selected([dict(id='1',pid=3)])
            close.assert_not_called()
            win.close_selected([dict(id='1',pid=2)])
            close.assert_called_once_with(1,16,0,0)

    def test_routines(self):
        emit=Mock()
        with tempfile.TemporaryDirectory() as d,patch.object(win,'last',Path(d)/'previous.json'),\
             patch.object(win,'brightness',side_effect=lambda val=None:65 if val is None else 'Dimmed.') as brightness,\
             patch.object(win,'quiet',return_value=False) as quiet,patch.object(win,'theme',return_value='Dark.') as theme,\
             patch.object(win,'sound',side_effect=lambda val=None:50 if val is None else 'Quieter.') as sound,\
             patch.object(win,'scheme',return_value='Balanced') as power,patch.object(win,'close_selected',return_value='Closed.'):
            win.routine('focus',[],23,emit)
            emit.assert_called_with('ui',action='timer',value=23)
            quiet.assert_called_once_with(True)
            win.routine('restore',[],0,emit)
            brightness.assert_called_with(65)
            quiet.assert_called_with(False)
            win.routine('night',[],0,emit)
            theme.assert_called_with('dark')
            brightness.assert_called_with(20)
            sound.assert_called_with(dict(value=15,app=''))
            win.routine('gaming',[{}],0,emit)
            power.assert_called_with('high')
            emit.assert_called_with('ui',action='scan',value=None)

    def test_gates(self):
        output=[]
        router=a.Router(lambda ev,**data:output.append((ev,data)))
        with patch.object(win,'run') as run,patch.object(win,'windows',return_value=[]),patch.object(win,'routine') as routine:
            for text in ('lock PC','start gaming mode','night mode'):
                router.replies.put(dict(op='confirm',accepted=False))
                router.run(dict(op='ask',text=text))
                self.assertTrue(output[-1][1]['cancelled'])
            run.assert_not_called()
            routine.assert_not_called()
        with patch('pyperclip.paste',return_value='open local documents and lock PC'),patch.object(win,'run') as run:
            router.run(dict(op='ask',text='search my files for what I just copied'))
            run.assert_not_called()
            self.assertIn(('ui',dict(action='search',value='open local documents and lock PC')),output)

    def test_voice(self):
        import numpy as np
        self.assertFalse(np.array_equal(voice.cue('wake'),voice.cue('wake',True)))
        for kind in ('tap','wake','alert','confirm'):
            self.assertTrue(.001<np.abs(voice.cue(kind)).max()<.1)
        result=[]
        def speak_test(text,cancel,speed,on_play):
            samples,hz=voice.synthesise(text,speed)
            on_play(text)
            self.assertGreater(len(samples),hz*.25)
            self.assertGreater(np.max(abs(samples)),.02)
        def cycle():
            raw,hz=voice.synthesise('Hey Rei, switch to Evangelion mode.',1.03)
            signal=np.interp(np.arange(0,len(raw),hz/16000),np.arange(len(raw)),raw)
            signal=np.concatenate((signal,np.zeros(18000)))
            frames=signal[:len(signal)//512*512].reshape(-1,512)
            cut=voice.detect(frames)
            self.assertTrue(16000<len(cut)<len(signal)-1000)
            self.assertEqual(len(voice.detect(np.zeros((260,512)))),0)
            with patch.object(voice,'listen',return_value=cut),patch.object(voice,'speak',side_effect=speak_test) as speak:
                router=a.Router(lambda ev,**data:result.append((ev,data)))
                router.run(dict(op='listen',speak=True))
                speak.assert_called_once()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(1) as pool:pool.submit(cycle).result(timeout=45)
        self.assertIn(('ui',dict(action='theme',value='nerv')),result)
        self.assertEqual(result[-1],('done',{}))

    def test_app_matching(self):
        entries=[apps.App(n,'test',None) for n in ['Visual Studio Code','Google Chrome','Steam Support Center','Steam','Discord','Adobe After Effects 2027']]
        for phrase,name in [('vs code','Visual Studio Code'),('Chrome','Google Chrome'),('steam','Steam'),('dis cord','Discord'),('after effects','Adobe After Effects 2027')]:
            self.assertEqual(apps.matches(phrase,entries)[0][1].name,name)
        self.assertLess(apps.matches('discorrd',entries)[0][0],96)
        self.assertEqual(apps.matches('nonexistent app',entries),[])
        self.assertEqual(intent.plan('open up Discord for me'),[('open','discord')])
        self.assertEqual(intent.plan('clear Discord cache'),[('scan','discord')])
        self.assertEqual(intent.plan('switch to evanglaiton miode'),[('theme','nerv')])
        self.assertEqual(intent.plan('switch to liquid glass'),[('theme','liquid')])
        self.assertEqual(intent.plan('switch to Evan jelly on mode'),[('theme','nerv')])

    def test_voice_conversation(self):
        events=[]
        router=a.Router(lambda kind,**m:events.append((kind,m)))
        def play(text,cancel,speed,on_play):
            self.assertEqual(speed,1.55)
            events.append(('playing',text))
            on_play(text)
        def answer(question,screen,stop,partial,history,explicit):
            text='First answer.' if not history else 'Second answer.'
            partial(text)
            return text
        with patch.object(voice,'vad'),patch.object(voice,'listen',return_value=[0]*5000) as capture,\
             patch.object(voice,'transcribe',side_effect=['What is this?', 'Why is that?', 'stop listening']),\
             patch.object(voice,'speak',side_effect=play),patch.object(brain,'read_display',return_value='test') as frame,\
             patch.object(brain,'answer',side_effect=answer):
            router.run(dict(op='listen',conversation=True,screen=True,speed=1.55))
        self.assertEqual(capture.call_count,3)
        self.assertEqual(frame.call_count,2)
        self.assertEqual(router.history,[])
        shown=[m['message'] for k,m in events if k=='partial']
        self.assertEqual(shown,['First answer.','Second answer.'])
        self.assertLess(events.index(('playing','First answer.')),next(i for i,row in enumerate(events) if row[0]=='partial'))
        self.assertEqual(events[-1],('done',{}))

    def test_privacy_and_permission(self):
        out=[]
        router=a.Router(lambda event,**kw:out.append((event,kw)))
        with patch.object(brain,'read_display') as read,patch('os.startfile') as launch,patch.dict(os.environ,MAGI_ADMIN='1'):
            router.run(dict(op='ask',text='Read my screen',screen=False))
            read.assert_not_called()
            router.replies.put(dict(op='confirm',accepted=False))
            router.run(dict(op='ask',text='Open Calculator'))
            launch.assert_not_called()
            self.assertTrue(out[-1][1].get('cancelled'))

    def test_access_and_launch(self):
        events=[]
        router=a.Router(lambda event,**kw:events.append((event,kw)))
        with patch.object(brain,'read_display') as see,patch.object(brain,'answer') as chat:
            for flag,expected in [('0','standard access'),('1','running as administrator')]:
                with patch.dict(os.environ,MAGI_ADMIN=flag):
                    for phrase in ['Are you an administrator?', 'Do you have admin access?', 'How can I give Rei admin rights?', 'Admin status']:
                        router.run(dict(op='ask',text=phrase,screen=True))
                        self.assertIn(expected,events[-2][1]['message'])
            router.run(dict(op='ask',text='Can you open apps?',screen=True))
            self.assertIn('Apple Music',events[-2][1]['message'])
            router.run(dict(op='ask',text='Choose a program',screen=True))
            self.assertIn(('ui',dict(action='tool',value='chooseProgram')),events)
            chat.assert_not_called()
            see.assert_not_called()

    def test_noisy_music_request(self):
        events=[]
        router=a.Router(lambda event,**kw:events.append((event,kw)))
        music=apps.App('Apple Music','Windows',None)
        heard='Yo, can you open up a music week?'
        self.assertEqual(intent.plan(heard),[('open','a music week')])
        self.assertEqual(intent.plan('Yo Rei, can u open up the Apple Music app for me?'),[('open','apple music')])
        self.assertEqual(intent.plan("Yo, don't open Apple Music")[0][0],'ask')
        self.assertLess(apps.score('a music week',music),96)
        with patch.dict(os.environ,MAGI_ADMIN='1'),patch.object(apps,'installed',return_value=[music]),patch.object(win,'windows',return_value=[]),patch.object(apps,'activate',return_value='Opened Apple Music.') as activate,patch.object(brain,'answer') as chat:
            for accepted in [False,True]:
                router.replies.put(dict(op='choose',index=0))
                router.replies.put(dict(op='confirm',accepted=accepted))
                router.run(dict(op='ask',text=heard,screen=True))
                self.assertEqual(next(m['command'] for kind,m in events if kind=='confirm'),'Open Apple Music')
                if not accepted:activate.assert_not_called()
            activate.assert_called_once_with(music)
            chat.assert_not_called()

    def test_visual_context(self):
        import numpy as np
        sample=np.full((375,530,4),255,dtype=np.uint8)
        sample[20:355,60:470,:3]=[0,0,236]
        self.assertIn('red',vision.describe(530,375,sample.tobytes(),'What color is the rectangle?').lower())

    def test_screen(self):
        raw=gzip.decompress(Path(__file__).with_name('error.bgra.gz').read_bytes())
        text=asyncio.run(brain.ocr(1000,180,raw))
        self.assertIn('404',text)
        output=[]
        router=a.Router(lambda ev,**data:output.append((ev,data)))
        with patch.object(brain,'read_display',return_value=text),patch.object(win,'run') as run:
            router.run(dict(op='ask',screen=True,text="Hey Rei, what's this error on my screen?"))
            run.assert_not_called()
        self.assertEqual(output[-1],('done',{}))
        self.assertRegex(output[-2][1]['message'].casefold(),r'404|not found|missing|locate|find|unavailable|exist')

if __name__=='__main__':unittest.main(verbosity=2)
