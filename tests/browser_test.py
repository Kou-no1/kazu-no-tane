"""Chromium DOM tests with inline assets and in-memory storage; localhost navigation is blocked by runtime policy."""
from pathlib import Path
import re,base64,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent

def data(name):return 'data:image/svg+xml;base64,'+base64.b64encode((ROOT/name).read_bytes()).decode()
def load(page):
 h=(ROOT/'index.html').read_text();h=re.sub(r'<link[^>]+>','',h);h=re.sub(r'<script[^>]+></script>','',h);page.set_content(h.replace('assets/icon.svg',data('assets/icon.svg')));page.add_style_tag(path=ROOT/'style.css');page.evaluate("Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)}})()})")
 for f in ['engine.js','storage.js','app.js']:page.add_script_tag(content=(ROOT/f).read_text().replace('assets/icon.svg',data('assets/icon.svg')).replace('assets/bear.svg',data('assets/bear.svg')))
def click(page,act,val=None):
 q=f'button[data-act="{act}"]'+(f'[data-val="{val}"]' if val is not None else '')
 page.locator(q).first.click(timeout=3000)
def fast(page,act,val=''):page.evaluate('(a)=>handle(a[0],a[1])',[act,str(val)])
def no_overflow(page,w,tag):
 ow=page.evaluate('document.documentElement.scrollWidth');assert ow<=w+1,(tag,w,ow)
def open_mode(page,m):page.evaluate('start('+json.dumps(m)+')')
def answer(page,m):
 if m in ('sum','diceCompare'):click(page,'roll','0');assert page.locator('[data-act=answer]').count()==0;click(page,'roll','1')
 elif m in ('solo','board'):click(page,'roll','0')
 if m=='count':
  for i in range(page.evaluate('p.values[0]')):fast(page,'mark',i)
 if m=='free12':
  for i,n in enumerate([6,4,2]):
   for _ in range(n-1):fast(page,'free',f'{i}:1')
  click(page,'check')
 elif m=='share':
  for i in range(page.evaluate('p.values[1]')):
   for _ in range(page.evaluate('p.correct.each')):fast(page,'give',i)
  click(page,'check')
 elif m=='shop':
  for _ in range(page.evaluate('p.correct')):fast(page,'basket',1)
  click(page,'check')
 elif m=='board':
  for _ in range(page.evaluate('p.correct')):fast(page,'move')
 else:
  v=page.evaluate('p.correct');click(page,'answer',v)
 assert 'できたね' in page.locator('.feedback').inner_text(),m

with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));load(page);page.screenshot(path=ROOT/'docs/home-mobile.png',full_page=True)
 modes=page.evaluate('Object.keys(E.configs)')
 for m in modes:
  open_mode(page,m);answer(page,m);no_overflow(page,390,m)
  if m in ('sum','count','compose','share'):page.screenshot(path=ROOT/f'docs/{m}-mobile.png',full_page=True)
  fast(page,'real');assert '誤飲' in page.locator('main').inner_text();fast(page,'realDone')
 print(f'{len(modes)} mode interaction flows passed at 390px',flush=True)
 open_mode(page,'sum');click(page,'roll','both');v=page.evaluate('p.correct');click(page,'answer',2 if v!=2 else 3);assert 'もういちど' in page.locator('.feedback').inner_text();click(page,'hint');click(page,'answer',v);assert page.evaluate('g.hinted')==1;click(page,'roll','0');assert not page.evaluate('g.answered');assert page.locator('[data-act=answer]:not([disabled])').count()>0
 open_mode(page,'solo');page.locator('[data-act=roll]').focus();page.keyboard.press('Enter');assert page.evaluate('readied()');click(page,'speak');print('retry, hint, reroll, keyboard and speech UI passed',flush=True)
 page.locator('#profile').click();page.locator('#newName').fill('きょうだい');click(page,'addProfile');assert page.evaluate('Object.keys(S.active(store.state).skills).length')==0;page.locator('[data-setting=reduce]').check();assert page.locator('body.reduce').count()==1
 print('profile separation and settings passed',flush=True)
 page.evaluate("document.querySelector('#notice').textContent=''")
 for w in [320,360,390,430,768,1200]:
  page.set_viewport_size({'width':w,'height':900});page.evaluate('home()');no_overflow(page,w,'home')
  if w==1200:page.screenshot(path=ROOT/'docs/home-desktop.png',full_page=True)
  for m in modes:
   open_mode(page,m)
   if m in ['sum','diceCompare']:page.evaluate("roll('both')")
   if m in ['solo','board']:page.evaluate("roll('0')")
   no_overflow(page,w,m)
   if m=='sum' and w in [1200,390]:page.screenshot(path=ROOT/('docs/dice-desktop.png' if w==1200 else 'docs/dice-mobile.png'),full_page=True)
  page.evaluate('parent()');no_overflow(page,w,'parent');print(f'{w}px: home, parent and 15 modes no horizontal overflow',flush=True)
 assert not errors,errors;b.close()
