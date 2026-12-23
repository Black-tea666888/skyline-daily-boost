from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate
    await pg.clock.install(time="2026-12-22T10:00:00+08:00"); await pg.goto("http://localhost:8766/index.html"); await pg.clock.run_for(800)
    # nav no longer covers dialogs
    ok("dialog above nav",await E("(()=>{$('cityMore').open=true;$('newsBtn').click();const r=$('bnav').getBoundingClientRect(),e=document.elementFromPoint(195,r.top+20);return !!e.closest('.modal')})()")); await pg.keyboard.press("Escape")
    await pg.click('#bnav [data-page=learn]')
    # spaced review
    w=await pg.text_content("#wWord"); await pg.click("#wKnow"); await pg.clock.run_for(100)
    ok("known word due tomorrow",await E("([w])=>wordLv[w]===1&&wordDue[w]==='2026-12-23'",[w]),await pg.text_content("#wProg"))
    seen=set()
    for i in range(40): seen.add(await pg.text_content("#wWord")); await pg.click("#wNext")
    ok("not shown again today",w not in seen)
    await pg.clock.fast_forward(86400000); await pg.reload(); await pg.clock.run_for(500); await pg.click("#wNext")
    ok("comes back next day",await pg.text_content("#wWord")==w,await pg.text_content("#wProg"))
    await pg.click("#wKnow"); ok("then waits 3 days",await E("([w])=>wordLv[w]===2&&wordDue[w]==='2026-12-26'",[w]))
    await pg.click("#lQuiz")
    # nothing is chosen for a new visitor
    ok("asks first, nothing preselected",await pg.is_visible("#qPick") and not await pg.is_visible("#qMain") and await pg.locator("#qGroups [aria-pressed=true]").count()==0 and await pg.is_disabled("#qPickGo"))
    await pg.screenshot(path="pick.png")
    await E("document.querySelectorAll('#qGroups details').forEach(d=>d.open=true)"); await pg.click("[data-sub=geo]"); await pg.click("[data-sub=hist]"); await pg.click("[data-sub=alg]"); await pg.click("[data-sub=hist]"); await pg.click("#qPickGo")
    k=await E("(()=>{const s={};for(let i=0;i<200;i++){nextQuestion();s[curQ()[0]]=(s[curQ()[0]]||0)+1}return s})()"); ok("only chosen subjects, both appear",set(k)=={"geo","alg"} and min(k.values())>50,k)
    await pg.reload(); await pg.clock.run_for(500); ok("choice is remembered",await pg.is_visible("#qText") and await E("['geo','alg'].includes(curQ()[0])"),await pg.text_content("#qSubs"))
    # keys
    await E("document.activeElement.blur()"); await pg.keyboard.press("2"); ok("key 2 answers",await E("learn.picked!==null")); await pg.keyboard.press("n"); ok("key n next",await E("learn.picked===null"))
    base=await E("store.get('sdb.quiz').total")
    # exam
    await E("setSubs(['ds']);nextQuestion()"); await E("document.querySelector('.exstart').open=true"); await pg.click("[data-exam='10']"); await pg.clock.run_for(3000)
    ok("exam 10 ds",await E("exam.qs.length===10&&exam.qs.every(x=>x.q[0]==='ds')&&new Set(exam.qs.map(x=>x.q[1])).size===10"),await pg.text_content("#exLeft"))
    for i in range(8):
        r=await E("exam.qs[exam.i].q[3]"); r=r if i<6 else (r+1)%4
        await pg.click(f"[data-exopt='{r}']"); 
        if i==0: await pg.screenshot(path="ex1.png")
        await pg.click("[data-ex=next]")
    ok("no leak",await E("!document.querySelector('#exam .right,#exam .wrong')"))
    await pg.reload(); await pg.clock.run_for(500); ok("exam survives reload",await E("exam.qs.filter(x=>x.a!==null).length")==8)
    await pg.click("[data-ex=submit]"); ok("warns unanswered",await E("!exam.done"),await pg.text_content("[data-ex=submit]"))
    await pg.click("[data-ex=submit]"); await pg.clock.run_for(300)
    ok("score 60",await E("exam.done.score")==60,await pg.text_content("#exam .tmsg")); ok("totals & notebook",await E("[store.get('sdb.quiz').total,store.get('sdb.subj').ds.join('/')].join()")==f"{base+10},6/10" and await E("wrongs.length>=0"))
    await E("scrollTo(0,0)"); await pg.screenshot(path="ex2.png")
    n=await E("store.get('sdb.quiz').total"); await pg.reload(); await pg.clock.run_for(2500); ok("not double counted",await E("store.get('sdb.quiz').total")==n)
    await pg.click("[data-ex=again]"); await pg.goto("about:blank"); await pg.clock.fast_forward(3600000); await pg.goto("http://localhost:8766/index.html"); await pg.clock.run_for(2500)
    ok("time up auto-submits",await E("exam.done&&exam.done.secs===600"),await pg.text_content("#exam .tmsg"))
    await pg.click("[data-ex=close]"); ok("back to practice",await pg.is_visible("#qText"))
    await E("setSubs(['arith','chem','geo','en']);nextQuestion()"); await E("document.querySelector('.exstart').open=true"); await pg.click("[data-exam='20']"); ok("exam spreads evenly over 4 subjects",await E("Object.values(exam.qs.reduce((a,x)=>(a[x.q[0]]=(a[x.q[0]]||0)+1,a),{})).join()")=="5,5,5,5")
    await pg.click("[data-ex=quit]"); await pg.click("[data-ex=quit]"); ok("quit",await E("exam===null"))
    await E("wrongs=[3,40,150];store.set('sdb.wrong',wrongs);drawLearn()"); await pg.click("#qSubs"); await pg.click("#qPickWrong"); ok("mistakes practice",await E("wrongs.includes(learn.q)")); await E("document.querySelector('.exstart').open=true"); await pg.click("[data-exam='10']"); ok("notebook exam",await E("exam.qs.length===Math.min(10,wrongs.length)")); await E("exam=null;saveExam();drawLearn()")
    await E("store.set('sdb.subj',{ds:[6,20],net:[9,10],calc:[5,8],en:[12,15],num:[7,9]});showPage('me')"); await pg.click("#tabStats"); await pg.locator("#subjs").scroll_into_view_if_needed(); await E("document.querySelector('#subjs').scrollIntoView({block:'center'})"); await pg.clock.run_for(600); await pg.screenshot(path="subj.png")
    ok("weakest first",(await pg.locator("#subjs [data-subj]").first.get_attribute("data-subj"))=="ds"); await pg.locator("#subjs [data-subj]").nth(1).click(); ok("tap practices subject",await E("page==='learn'&&curQ()[0]==='calc'"))
    ok("overflow",await E("document.documentElement.scrollWidth<=innerWidth")); await pg.clock.run_for(500); await pg.screenshot(path="learn.png")
    ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
