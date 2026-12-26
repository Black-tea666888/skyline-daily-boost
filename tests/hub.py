from base import *
# first page: four buttons that start things in one tap and show today's progress; timer in the menu; sounds in plain sight
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; W=pg.wait_for_timeout; T=lambda g: pg.text_content(f"#hub [data-go={g}] span")
    home=lambda: pg.click("#bnav [data-page=today]")
    await pg.goto("http://localhost:8766/index.html"); await W(1000); await E("document.querySelectorAll('.modal').forEach(m=>m.hidden=true)")
    ok("all four are on the first screen",await E("[...document.querySelectorAll('#hub button')].every(b=>{const q=b.getBoundingClientRect();return q.height>=60&&q.bottom<$('bnav').getBoundingClientRect().top})"))
    await pg.click("#hub [data-go=focus]"); await W(700); ok("focus starts with one tap",await E("page==='focus'&&timer.running")); await home(); await W(1500)
    ok("time left on the first page and in the menu",":" in await T("focus") and ":" in await pg.text_content("#bnav [data-page=focus]") and await E("document.querySelector('#hub [data-go=focus]').classList.contains('going')"),[await T("focus")])
    await pg.click("#hub [data-go=focus]"); await W(600); ok("tapping again opens it, still running",await E("page==='focus'&&timer.running")); await pg.click("#tStart"); await home(); await W(500); ok("paused is shown",":" in await T("focus") and ":" not in await pg.text_content("#bnav [data-page=focus]"))
    await E("timer.left=1;timer.total=1500"); await pg.click("#bnav [data-page=focus]"); await W(500); await pg.click("#tStart"); await W(1800); await home(); await W(500); ok("finished minutes are shown","25" in await T("focus"),await T("focus"))
    await pg.click("#hub [data-go=words]"); await W(600); ok("words open",await E("page==='learn'&&learnPane==='words'")); await pg.click("#wKnow"); await home(); await W(500); ok("words counted","1" in await T("words"),await T("words"))
    await E("(()=>{const w=WORDS[3][0];wordLv[w]=1;wordDue[w]='2020-01-01';drawHub()})()"); ok("reviews due are shown",await T("words")==await E("UI[lang].hub.due(1)"))
    await pg.click("#hub [data-go=quiz]"); await W(600); ok("quiz opens on the subject list",await E("page==='learn'&&learnPane==='quiz'&&learn.picking")); await E("setSubs(['geo']);learn.picking=false;nextQuestion()"); await pg.click("#qOpts .opt >> nth=0"); await home(); await W(500); ok("answers counted","1" in await T("quiz"),await T("quiz"))
    await pg.click("#hub [data-go=goals]"); await W(600); ok("goals open ready to type",await E("page==='me'&&tab==='goals'&&document.activeElement.type==='text'")); await pg.keyboard.type("Read"); await pg.keyboard.press("Enter"); await W(300); await E("document.activeElement.blur()"); await W(200); await home(); await W(500); ok("goal counted",await T("goals")==await E("UI[lang].hub.gDone(0,1)"),await T("goals"))
    # sounds
    await pg.click("#bnav [data-page=focus]"); await W(600); ok("nothing plays at first",await E("!noiseOn&&$('vol').hidden&&!document.querySelector('#sndPick [aria-pressed=true]')")); await pg.click("#sndPick [data-snd=rain]"); ok("tap plays",await E("noiseOn&&sndType==='rain'&&!$('vol').hidden&&document.querySelectorAll('#sndPick [aria-pressed=true]').length===1")); await pg.click("#sndPick [data-snd=waves]"); ok("another switches",await E("noiseOn&&sndType==='waves'")); await pg.click("#sndPick [data-snd=waves]"); ok("same again stops",await E("!noiseOn&&$('vol').hidden"))
    for w in [320,390]:
        await pg.set_viewport_size({"width":w,"height":700})
        for l in ["es","ja","zh","en"]:
            await E("l=>{showPage('focus');return toggleLang(l)}",l); await W(500); r=await E("[...document.querySelectorAll('#sndPick .chip')].filter(e=>{const g=document.createRange();g.selectNodeContents(e);const q=g.getBoundingClientRect(),b=e.getBoundingClientRect();return q.left<b.left||q.right>b.right}).map(e=>e.textContent)"); ok(f"sound names fit {w} {l}",not r,r)
            await E("l=>{showPage('today');return toggleLang(l)}",l); await W(500); r=await E("(()=>{const o=[];document.querySelectorAll('#hub b,#hub span,#bnav button,#sndPick .chip').forEach(e=>{if(e.offsetWidth&&e.scrollWidth>e.offsetWidth+1)o.push(e.textContent)});document.querySelectorAll('#hub span').forEach(e=>{if(e.offsetHeight>42)o.push('tall '+e.textContent)});return [o,document.documentElement.scrollWidth]})()"); ok(f"fits {w} {l}",not r[0] and r[1]<=w,r)
    # word meanings in the person's own language, and reviews that ask first
    await E("showPage('learn');setLearn('words')")
    for l in ["zh","es","ja","en"]:
        await E("l=>toggleLang(l)",l); await W(300); r=await E("(()=>{const m=WORDS.filter(w=>!meanOf(w[0])).length;learn.word=WORDS.findIndex(w=>w[0]==='borrow');delete wordLv.borrow;drawLearn();return [m,WORDS.length,$('wNat').textContent,!$('wNat').hidden,!$('wBox').hidden,$('wZh').textContent.length>5]})()"); ok("meanings "+l,(r[0]==0 and r[3] or l=="en" and not r[3]) and r[4] and r[5],r)
    ok("odd words are safe",await E("['constructor','toString','__proto__'].every(w=>meanOf(w)==='')"))
    await E("toggleLang('zh')"); await E("wordLv.borrow=1;wordDue.borrow='2020-01-01';learn.word=WORDS.findIndex(w=>w[0]==='borrow');drawLearn()"); ok("a review hides the meaning",await E("$('wBox').hidden&&!$('wShow').hidden")); await pg.click("#wShow"); ok("and shows it on request",await E("!$('wBox').hidden&&$('wShow').hidden&&$('wNat').textContent==='借入'")); await pg.click("#wKnow"); ok("known goes further away",await E("wordLv.borrow===2&&!learn.shown"))
    ok("every icon is drawn",await E("[...document.querySelectorAll('[data-ic]')].every(e=>getComputedStyle(e,'::before').maskImage.includes('svg')||getComputedStyle(e,'::before').webkitMaskImage.includes('svg'))")); ok("no errors",not errs,errs[:3]); await b.close(); print("FAILED",bad)
asyncio.run(main())
