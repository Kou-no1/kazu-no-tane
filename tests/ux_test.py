"""UI regression, continuous-play and geometry tests against actual Chromium DOM."""
from pathlib import Path
import re, json, base64
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
exec((ROOT/'tests/browser_test.py').read_text().split('with sync_playwright()')[0])

def box(page, selector):
    r=page.locator(selector).first.bounding_box();r['y']+=page.evaluate('scrollY');return r

def one_line(page, selector):
    return page.locator(selector).first.evaluate("""e=>{const range=document.createRange();range.selectNodeContents(e);const r=[...range.getClientRects()].filter(x=>x.width&&x.height);return new Set(r.map(x=>Math.round(x.top))).size===1&&e.scrollWidth<=e.clientWidth+1}""")

def dom_click(page,act,val=None):
    q=f'button[data-act="{act}"]'+(f'[data-val="{val}"]' if val is not None else '')
    page.locator(q).first.evaluate('e=>{if(e.disabled)throw Error("disabled");e.click()}')

def check_targets(page,w,mode):
    bad=page.evaluate("""w=>[...document.querySelectorAll('.game button:not([disabled])')].filter(e=>{const r=e.getBoundingClientRect(),a=e.dataset.act;if(!r.width||!r.height)return false;let m=a==='pip'?44:47;return r.width<m||r.height<m||r.x<-1||r.right>w+1||(!e.querySelector('svg')&&['check','next','hint','skip','finish','roll','peek','free','basket','give','take','answer','recount'].includes(a)&&e.scrollWidth>e.clientWidth+1)}).map(e=>[e.dataset.act,e.innerText,e.getBoundingClientRect().toJSON()])""",w)
    assert not bad,(w,mode,bad)

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));load(page)
    modes=page.evaluate('Object.keys(E.configs)')
    n=0
    for w in [320,360,390,430,669,768,1200]:
        page.set_viewport_size({'width':w,'height':844})
        for mode in modes:
            open_mode(page,mode)
            if mode in ['sum','diceCompare']:fast(page,'roll','both')
            if mode in ['solo','board']:fast(page,'roll','0')
            check_targets(page,w,mode);no_overflow(page,w,mode)
            if mode in ['shop','share','free12']:
                assert one_line(page,'.confirm-button'),(w,mode,'confirm wraps')
                r=box(page,'.confirm-button');assert r['width']>=200 and 48<=r['height']<=70,(w,mode,r)
                if mode=='shop':
                    for _ in range(page.evaluate('p.correct')):fast(page,'basket',1)
                elif mode=='free12':
                    page.evaluate('g.free=[6,4,2];game()')
                else:page.evaluate('g.share.fill(p.correct.each);game()')
                before=box(page,'.confirm-button');dom_click(page,'check');after=box(page,'.confirm-button')
                assert one_line(page,'.confirm-button'),(w,mode,'next wraps')
                assert abs(before['y']-after['y'])<=3 and abs(before['x']-after['x'])<=1,(w,mode,before,after)
                assert abs(before['width']-after['width'])<=1
                assert page.evaluate('g.answered')
                # A rapid second tap cannot skip the result; a deliberate next tap can.
                fast(page,'next');assert page.evaluate('g.answered')
                page.wait_for_timeout(310);dom_click(page,'next');assert not page.evaluate('g.answered')
                assert page.evaluate('g.played')==1
                if mode=='shop' and w==669:
                    page.evaluate('window.scrollTo(0,0)');page.screenshot(path=ROOT/'docs/ux-shop-669.png',full_page=True)
            n+=1
        print(f'{w}px: 15 modes, active target geometry + primary CTA',flush=True)
    print(f'{n} screen/mode combinations passed',flush=True)
    page.set_viewport_size({'width':390,'height':844})
    # Five rounds including skips, and restart with same options (10 as chosen range).
    open_mode(page,'count');page.evaluate("opts.max=10;opts.session=3;newProblem()")
    click(page,'skip');assert page.evaluate('g.played')==1
    for i in range(2):
        for j in range(page.evaluate('p.values[0]')):fast(page,'mark',j)
        click(page,'answer',page.evaluate('p.correct'));click(page,'next')
    assert page.evaluate("route==='result'&&g.played===3&&g.done===2&&g.skipped===1")
    click(page,'again');assert page.evaluate('opts.max===10&&opts.session===3&&g.played===0')
    print('mixed 3-round session, skips, result and same-settings replay passed',flush=True)
    # 20 consecutive questions, no reset or count loss.
    open_mode(page,'shop');page.evaluate('opts.session=0;game()')
    for i in range(20):
        for _ in range(page.evaluate('p.correct')):dom_click(page,'basket',1)
        dom_click(page,'check');assert page.evaluate('g.answered');page.wait_for_timeout(310);dom_click(page,'next')
    assert page.evaluate('g.played===20&&g.done===20&&route==="game"')
    click(page,'finish');assert page.evaluate('route==="result"');print('20 consecutive free-play rounds via buttons passed',flush=True)
    # Exact equal scheduled round and retaining the side already rolled.
    open_mode(page,'diceCompare');page.evaluate('g.played=2;game()');click(page,'roll','1');right=page.evaluate('g.rolls[1]');click(page,'roll','0');assert page.evaluate('g.rolls[1]')==right and page.evaluate('g.rolls[0]')==right
    # Count correction, keyboard navigation, open settings retained.
    open_mode(page,'count');click(page,'mark','0');click(page,'recount');assert page.evaluate('g.marks.length===0')
    page.locator('.play-settings summary').click();page.locator('[data-option=max]').select_option('10');assert page.locator('.play-settings').evaluate('e=>e.open')
    for j in range(page.evaluate('p.values[0]')):fast(page,'mark',j)
    page.locator(f'[data-act=answer][data-val="{page.evaluate("p.correct")}"]').focus();page.keyboard.press('Enter');assert page.evaluate('g.answered')
    assert page.locator('.next-button').evaluate('e=>document.activeElement===e')
    print('independent dice, count reset, settings persistence, keyboard continuation passed',flush=True)
    assert not errors,errors;b.close()
