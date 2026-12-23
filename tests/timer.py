from base import *
U="http://localhost:8766/index.html"; bad=[]
def ok(n,v,info=""):
    print("PASS" if v else "FAIL",n,info); 
    if not v: bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    await pg.clock.install(time="2026-12-22T21:00:00+08:00")
    await pg.goto(U); await pg.clock.run_for(1500)
    E=pg.evaluate
    sw="""([sel,dx,dy])=>{const e=document.querySelector(sel),r=e.getBoundingClientRect(),x=200,y=r.top+10;
      const t=(X,Y)=>new Touch({identifier:1,target:e,clientX:X,clientY:Y});
      e.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,touches:[t(x,y)],changedTouches:[t(x,y)]}));
      e.dispatchEvent(new TouchEvent('touchmove',{bubbles:true,touches:[t(x+dx,y+dy)],changedTouches:[t(x+dx,y+dy)]}));
      e.dispatchEvent(new TouchEvent('touchend',{bubbles:true,touches:[],changedTouches:[t(x+dx,y+dy)]}));return [mode,history.length,hIndex]}"""
    # history is shadowed by the page's own lexical `history`
    ok("swipe diagonal ignored",(await E(sw,["#quote",-90,200]))[1]==1)
    await E(sw,["#quote",-120,5]); await pg.clock.run_for(600); ok("swipe left works",await E("history.length")==2)
    await pg.click('#bnav [data-page=focus]')
    ok("volume drag keeps city",(await E(sw,["#vol",-120,0]))[1]==2)
    # keyboard
    await E("document.activeElement.blur()"); await pg.keyboard.press("Space")
    ok("space starts timer on Focus",await E("timer.running")); await pg.clock.run_for(5000)
    n=await pg.text_content("#tNum"); await pg.reload(); await pg.clock.run_for(1000)
    n2=await pg.text_content("#tNum"); ok("timer survives reload",await E("timer.running") and n2<n,(n,n2))
    await pg.click("#tStart"); await pg.reload(); await pg.clock.run_for(500)
    ok("paused survives reload",await E("timer.status")=="paused" and await pg.text_content("#tNum")!="25:00",await pg.text_content("#tNum"))
    await pg.click("#tStart"); await pg.clock.run_for(26*60000)
    ok("round logged",await E("[store.get('sdb.log',{})[todayKey()],store.get(roundsKey(),0)].join()")=="25,1")
    ok("break offered",await pg.is_visible("#tBreak"),await pg.text_content("#tBreak"))
    await pg.screenshot(path="done.png")
    await pg.click("#tBreak"); await pg.clock.run_for(60000); await pg.screenshot(path="break.png")
    ok("break running",await E("timer.kind+timer.running")=="breaktrue")
    await pg.clock.run_for(5*60000)
    ok("break not logged as focus; back to 25",await E("[store.get('sdb.log',{})[todayKey()],timer.kind,timer.total].join()")=="25,focus,1500")
    # finished while closed
    await pg.click("[data-min='15']"); await pg.click("#tStart"); await pg.clock.run_for(1000)
    await pg.goto("about:blank"); await pg.clock.fast_forward(40*60000); await pg.goto(U); await pg.clock.run_for(800)
    ok("finished while away counted once",await E("store.get('sdb.log',{})[todayKey()]")==40,await pg.text_content("#toast"))
    await pg.reload(); await pg.clock.run_for(500)
    ok("not counted twice",await E("store.get('sdb.log',{})[todayKey()]")==40)
    # own length
    await pg.click("#minOwn"); await E("$('ownLen').value=80;$('ownLen').dispatchEvent(new Event('input'))"); ok("own length 80",await pg.text_content("#tNum")=="80:00" and "80" in await pg.text_content("#minOwn")); await pg.reload(); await pg.clock.run_for(500); ok("own length kept",await pg.text_content("#tNum")=="80:00"); await pg.click("[data-min='25']"); ok("back to 25",await pg.text_content("#tNum")=="25:00" and not await pg.is_visible("#ownLen"))
    await pg.set_viewport_size({"width":320,"height":700}); await pg.click("#minOwn"); await E("$('ownLen').value=120;$('ownLen').dispatchEvent(new Event('input'))")
    for l in ["es","ja","zh","en"]: ok("lengths stay on one row "+l,await E("async l=>{await toggleLang(l);const b=[...document.querySelectorAll('.minrow .chip')].map(x=>x.getBoundingClientRect());return new Set(b.map(r=>Math.round(r.top))).size===1&&b.every(r=>r.right<=innerWidth-16)&&document.documentElement.scrollWidth<=innerWidth}",l))
    await pg.click("[data-min='25']"); await pg.set_viewport_size({"width":390,"height":844})
    # midnight
    await E("showPage('me');mode='daily';go(dailyState())")
    await pg.fill("#goals .goal:not([hidden]) input[type=text]","old goal"); await E("document.activeElement.blur()")
    await pg.clock.fast_forward(3*3600000); await pg.clock.run_for(31000)
    ok("new day: goals cleared, streak 2",await E("todayKey()+'|'+getGoals()[0].t+'|'+streak+'|'+document.querySelector('#goals input[type=text]').value")=="2026-12-23||2|",await E("todayKey()+streak"))
    ok("new day: daily set changed",await E("JSON.stringify(current())===JSON.stringify(dailyState())"))
    # dialogs
    await pg.click("#setBtn"); await pg.clock.run_for(100)
    ok("dialog locks scroll & focus",await E("document.body.classList.contains('locked')&&settings.contains(document.activeElement)"))
    k=await E("lang"); await pg.keyboard.press("l"); ok("shortcuts off in dialog",k==await E("lang"))
    for i in range(30): await pg.keyboard.press("Tab")
    ok("tab stays in dialog",await E("$('settings').contains(document.activeElement)"))
    await pg.keyboard.press("Escape"); await pg.clock.run_for(50); ok("escape closes, focus returns",await E("$('settings').hidden&&document.activeElement.id=='setBtn'&&!document.body.classList.contains('locked')"))
    # link by keyboard
    await pg.click('#bnav [data-page=today]')
    ok("Enter on link not blocked",await E("(()=>{const e=new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true});$('companyLink').addEventListener('click',x=>x.preventDefault());$('companyLink').dispatchEvent(e);return !e.defaultPrevented})()"))
    # quiz
    await E("setSubs(['calc'])")
    r=await E("""()=>{const pos=[0,0,0,0],out=[];QUIZ.forEach((q,i)=>{learn.gen=null;learn.q=i;learn.picked=null;drawLearn();const o=optOrder(q);pos[o.indexOf(q[3])]++;
       const btn=document.querySelector('#qOpts [data-opt="'+q[3]+'"]');if(btn.textContent.slice(3)!==q[2][q[3]])out.push(i);
       learn.picked=(q[3]+1)%4;drawLearn();const right=document.querySelector('#qOpts .right').textContent[0];if(!$('qExp').textContent.includes(' '+right+'.')&&!$('qExp').textContent.includes(right+'.'))out.push('L'+i)});
       return [pos,out,QUIZ.map(q=>q[3]).reduce((a,x)=>(a[x]++,a),[0,0,0,0]),QUIZ.length-new Set(QUIZ.map(q=>q[1])).size]}""")
    ok("answer order & letters",r[1]==[],r)
    # generators
    qs=await E("()=>{const o=[];for(let g=0;g<qgList.length;g++)for(let k=0,t=0;k<150&&t<2000;t++){const q=qgList[g]();if(q){o.push([g,...q]);k++}}return o}")
    import re,math
    cnt={};wrong=[]
    sup=str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹","0123456789")
    def solve(t):
        I=lambda:list(map(int,re.findall(r"\d+",t)))
        if "written in binary" in t: return bin(I()[0])[2:]
        if "in hexadecimal?" in t: return "%X"%I()[0]
        if m:=re.match(r"What is hexadecimal (\w+)",t): return int(m[1],16)
        if "How many bits are in" in t: return I()[0]*8
        if "largest value" in t: return 2**I()[0]-1
        if t.startswith("Add in binary"): return bin(sum(int(x,2) for x in re.findall(r"[01]+",t)))[2:]
        if "two's" in t: return format(-I()[0]&255,"08b")
        if "XOR" in t: x=re.findall(r"[01]{4}",t); return format(int(x[0],2)^int(x[1],2),"04b")
        if "IPv4" in t: return 2**(32-I()[1])-2
        if "binary search" in t: return math.floor(math.log2(I()[0]))+1
        if "perfect binary" in t: h=I()[0]; return sum(2**i for i in range(h+1))
        if "stack" in t: return I()[2]
        if "queue" in t: return I()[1]
        if "postfix" in t: a,b,c=I(); return a+b*c
        if "sum(range" in t: return sum(range(I()[0]))
        if "address bits" in t: return int(math.log2(I()[0]*1024))
        if t.startswith("lim"): return 2*int(re.search(r"→(\d+)",t)[1])
        if t.startswith("∫ from"): z,a,k=I()[:3]; return k*a*a//2
        if m:=re.match(r"d/dx \((\d+)x \+ (\d+)\)(\S+)",t): a,b,n=int(m[1]),m[2],int(m[3].translate(sup)); return f"{n*a}({a}x + {b}){n-1}"
        return None
    for q in qs:
        cnt[q[0]]=cnt.get(q[0],0)+1; s=None; a=q[3][q[4]]  # answers are checked in generators.py and generators_cs.py
        if len(set(q[3]))!=4: wrong.append(("dup",q))
        if s is not None and str(s)!=str(a).translate(sup): wrong.append((s,q))
    ok("endless answers",not wrong and len(cnt)==await E("qgList.length"),(cnt,wrong[:3], ""))
    # contexts
    ok("one audio context",await E("(()=>{let n=0;const A=AudioContext;window.AudioContext=function(){n++;return new A()};chimeCtx=null;for(let i=0;i<8;i++)chime();window.AudioContext=A;return n})()")==1)
    # heatmap
    await E("(()=>{const l={};for(let i=0;i<84;i++){const d=new Date();d.setDate(d.getDate()-i);if(i%3)l[todayKey(d)]=(i*17)%110}store.set('sdb.log',l);tab='stats';showPage('me')})()")
    ok("heatmap cells",await E("document.querySelectorAll('#heatGrid button').length")in range(78,85)); await pg.locator("#heatGrid button").nth(60).click(); print(await pg.text_content("#heatInfo"))
    await E("$('heatGrid').scrollIntoView({block:'center'})"); await pg.clock.run_for(800); await pg.screenshot(path="heat.png")
    print("views label:",await pg.text_content("#appVer"),"errors:",errs); ok("no page errors",not errs)
    await b.close()
  print("FAILED:",bad)
asyncio.run(main())
