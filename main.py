from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.graphics import Color, Rectangle
from kivy.clock import Clock
import json, os, re, difflib, urllib.request, urllib.parse, ast, operator, threading, random
from datetime import datetime

BG=(0.05,0.07,0.12,1); CARD=(0.11,0.14,0.23,1); GOLD=(0.85,0.65,0.15,1); WHITE=(1,1,1,1); GREY=(0.75,0.78,0.85,1)

def make_btn(text, gold=False):
    return Button(text=text, background_normal='', background_color=GOLD if gold else CARD,
                  color=(0,0,0,1) if gold else WHITE, bold=True)

def make_input(hint, multiline=False, height=50):
    return TextInput(hint_text=hint, multiline=multiline, size_hint_y=None if not multiline else 1,
                     height=height, background_normal='', background_color=CARD,
                     foreground_color=WHITE, hint_text_color=GREY, padding=[12,12])

def title(text):
    return Label(text=f'[b][color=d9a626]{text}[/color][/b]', markup=True, font_size=26,
                 size_hint_y=None, height=42)

def nav_bar(screen):
    nav=BoxLayout(size_hint_y=None, height=54, spacing=8)
    for name,label in [('chat','Chat'),('teach','Teach'),('notes','Notes'),('quiz','BMX Quiz')]:
        b=make_btn(label, gold=(screen.name==name))
        b.bind(on_press=lambda x,n=name: setattr(screen.manager,'current',n))
        nav.add_widget(b)
    return nav

def scroll_label():
    lab=Label(text='', size_hint_y=None, valign='top', halign='left', color=WHITE)
    lab.bind(texture_size=lab.setter('size'))
    lab.bind(width=lambda s,w: setattr(s,'text_size',(w,None)))
    sc=ScrollView(); sc.add_widget(lab)
    return sc, lab

class Base(Screen):
    def __init__(self, app, name, **kw):
        super().__init__(name=name, **kw); self.app=app
        with self.canvas.before:
            Color(*BG); self.rect=Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda s,v:setattr(self.rect,'pos',v),
                  size=lambda s,v:setattr(self.rect,'size',v))
        self.lay=BoxLayout(orientation='vertical', padding=12, spacing=10)
        self.add_widget(self.lay)
    def finish(self): self.lay.add_widget(nav_bar(self))

class ChatScreen(Base):
    def __init__(self, app):
        super().__init__(app,'chat')
        self.lay.add_widget(title('BAYMAX  SIZLA'))
        sc,self.chat=scroll_label()
        self.chat.text='SIZLA: Hello Tavonga, I am Baymax. Ask me anything.\n\n'
        self.lay.add_widget(sc)
        row=BoxLayout(size_hint_y=None, height=52, spacing=8)
        self.entry=make_input('Ask SIZLA...')
        self.entry.bind(on_text_validate=lambda x:self.send())
        send=make_btn('Send',True); send.size_hint_x=None; send.width=90
        send.bind(on_press=lambda x:self.send())
        row.add_widget(self.entry); row.add_widget(send); self.lay.add_widget(row)
        self.finish()
    def show(self,s,m): self.chat.text+=f'{s}: {m}\n\n'
    def send(self):
        t=self.entry.text.strip()
        if not t: return
        self.show('You',t); self.entry.text=''
        def work():
            ans=self.app.brain.get_response(t)
            Clock.schedule_once(lambda dt:self.show('SIZLA',ans))
        threading.Thread(target=work,daemon=True).start()

class TeachScreen(Base):
    def __init__(self, app):
        super().__init__(app,'teach')
        self.lay.add_widget(title('Teach Library'))
        self.q=make_input('Question e.g. what is aura')
        self.a=make_input('Answer BMX should say...', multiline=True)
        self.lay.add_widget(self.q); self.lay.add_widget(self.a)
        save=make_btn('Teach BMX',True); save.size_hint_y=None; save.height=50
        save.bind(on_press=self.save); self.lay.add_widget(save)
        sc,self.list=scroll_label(); self.lay.add_widget(sc)
        self.finish()
    def on_enter(self): self.refresh()
    def refresh(self):
        items=self.app.brain.database.items()
        self.list.text='\n'.join(f'Q: {k}\nA: {v}\n' for k,v in items) or 'Nothing taught yet.'
    def save(self,x):
        q=self.app.brain.clean(self.q.text); a=self.a.text.strip()
        if q and a:
            self.app.brain.database[q]=a; self.app.brain.save()
            self.q.text=''; self.a.text=''; self.refresh()

class NotesScreen(Base):
    def __init__(self, app):
        super().__init__(app,'notes')
        self.file=os.path.join(app.user_data_dir,'notes.txt')
        self.lay.add_widget(title('My Notes'))
        self.notes=make_input('Type your notes here...', multiline=True)
        if os.path.exists(self.file):
            self.notes.text=open(self.file,encoding='utf-8').read()
        self.notes.bind(text=lambda s,v: open(self.file,'w',encoding='utf-8').write(v))
        self.lay.add_widget(self.notes)
        self.lay.add_widget(Label(text='Auto-saved', color=GREY, size_hint_y=None, height=24))
        self.finish()

class QuizScreen(Base):
    BUILTIN=[("What is 7 x 8?","56"),("Capital of Zimbabwe?","harare"),
             ("Who created SIZLA?","tavonga"),("Which planet is the Red Planet?","mars"),
             ("How many days in a leap year?","366"),("What is 15 + 27?","42")]
    def __init__(self, app):
        super().__init__(app,'quiz'); self.score=0; self.total=0; self.current=None
        self.lay.add_widget(title('BMX Quiz'))
        self.label=Label(text='Press Start, BMX will quiz you.', font_size=19, color=WHITE,
                         halign='center', valign='middle')
        self.label.bind(width=lambda s,w:setattr(s,'text_size',(w,None)))
        self.lay.add_widget(self.label)
        self.entry=make_input('Your answer...')
        self.entry.bind(on_text_validate=lambda x:self.check())
        self.lay.add_widget(self.entry)
        start=make_btn('Start / Next Question',True); start.size_hint_y=None; start.height=52
        start.bind(on_press=lambda x:self.next_q()); self.lay.add_widget(start)
        check=make_btn('Check Answer'); check.size_hint_y=None; check.height=52
        check.bind(on_press=lambda x:self.check()); self.lay.add_widget(check)
        self.finish()
    def questions(self):
        taught=[(k+'?',v.lower()) for k,v in self.app.brain.database.items() if len(v)<60]
        return self.BUILTIN+taught
    def next_q(self):
        self.current=random.choice(self.questions())
        self.label.text=self.current[0]; self.entry.text=''
    def check(self):
        if not self.current: self.label.text='Press Start first.'; return
        self.total+=1
        if self.current[1] in self.entry.text.lower().strip():
            self.score+=1; self.label.text=f'Correct!\nScore: {self.score}/{self.total}'
        else:
            self.label.text=f'Wrong. Answer: {self.current[1]}\nScore: {self.score}/{self.total}'
        self.current=None

class Brain:
    def __init__(self, app):
        self.db_file=os.path.join(app.user_data_dir,'database.json')
        self.learning=None; self.database=self.load()
    def clean(self,t):
        return re.sub(r'\s+',' ',re.sub(r'[^a-z0-9 ]','',t.lower().strip())).strip()
    def load(self):
        if os.path.exists(self.db_file):
            try: return json.load(open(self.db_file,encoding='utf-8'))
            except: pass
        return {"hello":"Hello Tavonga!","hi":"Hi bro!",
                "what is your name":"I am SIZLA, also called Baymax. You created me.",
                "who created you":"Tavonga Madhambure created me."}
    def save(self): json.dump(self.database,open(self.db_file,'w',encoding='utf-8'),indent=4)
    def search(self,q):
        try:
            url=f"https://api.duckduckgo.com/?q={urllib.parse.quote(q)}&format=json&no_html=1"
            data=json.loads(urllib.request.urlopen(url,timeout=5).read().decode())
            if data.get('AbstractText') or data.get('Answer'):
                return data.get('AbstractText') or data.get('Answer')
            topic=q.replace('who is ','').replace('what is ','').title()
            req=urllib.request.Request(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(topic)}",
                headers={'User-Agent':'SIZLA/1.0'})
            return json.loads(urllib.request.urlopen(req,timeout=5).read().decode()).get('extract')
        except: return None
    def calc(self,expr):
        ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
             ast.Div:operator.truediv,ast.USub:operator.neg}
        def c(n):
            if isinstance(n,ast.Expression): return c(n.body)
            if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return n.value
            if isinstance(n,ast.BinOp) and type(n.op) in ops: return ops[type(n.op)](c(n.left),c(n.right))
            if isinstance(n,ast.UnaryOp) and type(n.op) in ops: return ops[type(n.op)](c(n.operand))
            raise ValueError
        return c(ast.parse(expr,mode='eval'))
    def get_response(self,text):
        if self.learning:
            self.database[self.learning]=text; self.save(); self.learning=None
            return 'Got it, I learned that.'
        raw=text.strip()
        if re.fullmatch(r'[0-9+\-*/(). ]+',raw) and any(o in raw for o in '+-*/'):
            try: return f'{raw} = {self.calc(raw)}'
            except: return 'Wrong maths bro.'
        c=self.clean(raw)
        if re.search(r'\btime\b',c): return 'Time is '+datetime.now().strftime('%I:%M %p')
        if re.search(r'\bdate\b|\btoday\b',c): return 'Today is '+datetime.now().strftime('%A, %d %B %Y')
        if c in self.database: return self.database[c]
        m=difflib.get_close_matches(c,self.database.keys(),n=1,cutoff=0.6)
        if m: return self.database[m[0]]
        ans=self.search(c)
        if ans:
            self.database[c]=ans; self.save(); return ans+'\n[Learned from internet]'
        self.learning=c
        return "I don't know. Type the answer to teach me, or use Teach Library."

class SIZLAApp(App):
    def build(self):
        self.title='Baymax - SIZLA'; self.brain=Brain(self)
        sm=ScreenManager(transition=SlideTransition())
        for screen in [ChatScreen,TeachScreen,NotesScreen,QuizScreen]:
            sm.add_widget(screen(self))
        return sm

if __name__=='__main__':
    SIZLAApp().run()
