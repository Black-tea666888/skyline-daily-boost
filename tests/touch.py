from base import *
# dialogs and the Back button, pull down to close, throwing cards, share picture and sounds without a freeze
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:"localStorage" in str(e) or errs.append(str(e))); E=pg.evaluate; W=pg.wait_for_timeout; s=await c.new_cdp_session(pg)
    async def drag(x,y,dx,dy,steps=8,hold=0):
        await s.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
        for i in range(1,steps+1): await s.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+dx*i/steps,"y":y+dy*i/steps}]}); await W(16+hold)
        await s.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]}); await W(650)
    await pg.goto("about:blank"); await pg.goto("http://localhost:8766/index.html"); await W(900); await E("document.querySelectorAll('.modal').forEach(m=>m.hidden=true)"); await W(300)
    L=lambda: E("openLayer()&&openLayer().id"); P=lambda: E("page")
    # Back
    await pg.click("#shareBtn"); await W(300); ok("share opens",await L()=="modal"); await pg.go_back(); await W(400); ok("Back closes the dialog on Today",await L() is None and "index.html" in pg.url)
    await pg.click("#bnav [data-page=me]"); await W(500); await pg.click("#setBtn"); await W(300); await pg.go_back(); await W(400); ok("Back closes settings, page stays",await L() is None and await P()=="me")
    await pg.click("#setBtn"); await W(300); await E("$('settings').hidden=true"); await W(400); await pg.go_back(); await W(400); ok("after closing by hand Back goes to Today",await P()=="today" and "index.html" in pg.url)
    await pg.click("#bnav [data-page=focus]"); await W(500); await E("enterZen()"); await W(400); await pg.go_back(); await W(500); ok("Back leaves full screen",await L() is None and await P()=="focus" and not await E("document.body.classList.contains('zen')"))
    await pg.go_back(); await W(400); ok("then to Today",await P()=="today"); await pg.go_back(); await W(500); ok("then leaves",pg.url=="about:blank",pg.url); await pg.go_forward(); await W(1000)
    for q in ["settings","favs","world"]: await E("q=>{$(q).hidden=false}",q); await W(30); await E("q=>{$(q).hidden=true}",q); await W(30)
    await W(400); ok("quick open and close keeps the page",await P()=="today" and "index.html" in pg.url)
    # pull down
    await pg.click("#bnav [data-page=me]"); await W(500); await pg.click("#setBtn"); await W(400); r=await E("(()=>{const q=$('settings').querySelector('.box').getBoundingClientRect();return [q.left+60,q.top+16]})()")
    await drag(r[0],r[1],0,40,8,40); ok("a small pull springs back",await L()=="settings" and await E("!$('settings').querySelector('.box').style.translate")); await drag(r[0],r[1],5,260); ok("pull down closes",await L() is None and await E("!$('settings').querySelector('.box').style.translate"))
    # words
    await E("showPage('learn');setLearn('words')"); await W(700); r=await E("(()=>{const q=$('wZh').getBoundingClientRect();return [200,q.top+6]})()"); w=await E("WORDS[learn.word][0]"); await drag(*r,170,4); ok("throw right: known",await E("w=>wordLv[w]===1",w) and await E("WORDS[learn.word][0]")!=w)
    w=await E("WORDS[learn.word][0]"); await drag(*r,-170,4); ok("throw left: again",not await E("w=>wordLv[w]",w) and await E("WORDS[learn.word][0]")!=w); w=await E("WORDS[learn.word][0]"); await drag(*r,30,-160); ok("scrolling keeps the word",await E("WORDS[learn.word][0]")==w)
    # quiz
    await E("setSubs(['geo']);setLearn('quiz');nextQuestion()"); await W(500); q=await pg.text_content("#qText"); r=await E("(()=>{const q=$('qText').getBoundingClientRect();return [220,q.top+8]})()"); await drag(*r,-180,3); ok("unanswered question stays",await pg.text_content("#qText")==q); await pg.click("#qOpts .opt >> nth=0"); await W(500); await E("scrollTo(0,0)"); r=await E("(()=>{const q=$('qText').getBoundingClientRect();return [220,q.top+8]})()"); await drag(*r,-180,3); ok("answered: throw for the next",await pg.text_content("#qText")!=q)
    # moving cards never stretch the page
    await E("window.MX=[0,0];window.MR=1;(function f(){MX[0]=Math.max(MX[0],innerWidth);MX[1]=Math.max(MX[1],$('bnav').getBoundingClientRect().bottom);MR&&requestAnimationFrame(f)})()")
    for l in ["words","quiz"]:
        await E("l=>setLearn(l)",l); await W(300); await drag(200,200,170,3); await drag(200,200,-170,3)
    for q in ["today","focus","learn","me","today"]: await pg.click(f"#bnav [data-page={q}]"); await W(650)
    await drag(200,330,-170,3); await drag(200,330,170,3); r=await E("(MR=0,MX)"); ok("page never stretches, menu stays",r[0]==390 and r[1]<=844,r)
    # share picture and sound on a slowed processor
    await E("showPage('today')"); await W(600); await s.send("Emulation.setCPUThrottlingRate",{"rate":4}); t=await E("(()=>{const t=performance.now();$('shareBtn').click();return performance.now()-t})()"); ok("share reacts at once",t<60 and await E("!$('modal').hidden&&$('dlBtn').disabled"),round(t)); await pg.wait_for_function("!$('dlBtn').disabled",timeout=15000); ok("picture arrives",await E("$('shareImg').decode().then(()=>[$('shareImg').naturalWidth,$('shareImg').naturalHeight].join())")=="1080,1350"); await E("$('modal').hidden=true")
    for k in ["waves","rain","stream","white"]:
        t=await E("k=>{sndType=k;const t=performance.now();noise(true);return performance.now()-t}",k); await pg.wait_for_function("k=>Object.keys(soundKept).some(x=>x.startsWith(k))",arg=k,timeout=20000); ok("sound "+k,t<100 and await E("k=>{const d=soundKept[Object.keys(soundKept).find(x=>x.startsWith(k))];let m=0,n=0;for(const v of d){m=Math.max(m,Math.abs(v));if(v!==v)n++}return d.length>200000&&m>.05&&m<3&&!n&&noiseOn}",k),round(t))
    # tilt on phones that ask first
    for grant in ["granted","denied"]:
        q=await c.new_page(); q.on("pageerror",lambda e:errs.append(str(e))); await q.add_init_script("localStorage.removeItem('sdb.prefs');window.asked=0;window.DeviceOrientationEvent=class extends Event{constructor(t,o){super(t);Object.assign(this,o)}static requestPermission(){asked++;return Promise.resolve('%s')}}"%grant); await q.goto("http://localhost:8766/index.html"); await q.wait_for_timeout(900); await q.evaluate("document.querySelectorAll('.modal').forEach(m=>m.hidden=true);prefs.live='off'")
        first=await q.evaluate("prefs.tilt+asked"); await q.evaluate("$('settings').hidden=false;drawSettings()"); await q.click("[data-pref=tilt][data-val=on]"); await q.wait_for_timeout(500)
        await q.evaluate("(async()=>{for(const g of [0,14]){dispatchEvent(new DeviceOrientationEvent('deviceorientation',{gamma:g,beta:40}));await new Promise(r=>setTimeout(r,80))}})()"); lx=await q.evaluate("parseFloat(wrapEl.style.getPropertyValue('--lx'))||0"); r=await q.evaluate("[prefs.tilt,asked]"); ok("tilt "+grant,first=="off0" and r[0]==("on" if grant=="granted" else "off") and r[1]>=1 and (lx>.3)==(grant=="granted"),[first,r,lx]); await q.close()
    await E("noise(false)"); ok("no errors",not errs,errs[:3]); await b.close(); print("FAILED",bad)
asyncio.run(main())
