from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate
    await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(700)
    ok("every solution belongs to a question",await E("Object.keys(STEPS).every(k=>QUIZ.some(q=>q[1]===k))"),await E("Object.keys(STEPS).length"))
    ok("the last step reaches the marked answer",not (r:=await E("QUIZ.filter(q=>q[0]!=='calc'&&STEPS[q[1]]).filter(q=>{const n=t=>t.replace(/[\\s⇒,]/g,''),l=n(STEPS[q[1]].at(-1));return !(l.includes(n(q[2][q[3]]))||n(q[2][q[3]]).includes(l))}).map(q=>q[1]+' | '+q[2][q[3]])")),r)
    ok("every subject can be chosen and has at least 10 questions",await E("(()=>{const g=GROUPS.flatMap(x=>x[1]);return new Set(g).size===g.length&&g.every(k=>bankFor(k).length>=10||gensFor(k).length)&&QUIZ.every(q=>g.includes(q[0]))})()"),await E("[GROUPS.length,GROUPS.flatMap(x=>x[1]).length,QUIZ.length,Math.min(...GROUPS.flatMap(x=>x[1]).map(k=>bankFor(k).length))]"))
    ok("old science choice becomes its new subjects",await E("splitSci(['sci','geo']).join()")=="phys,chem,bio,astro,earth,geo")
    await E("showPage('learn');setLearn('quiz');setSubs([]);drawLearn()"); await pg.click("[data-g=arts] summary"); await pg.click("[data-all=arts]"); await pg.click("[data-sub=film]"); ok("choose a whole field, then drop one",await E("learn.subs.join()")=="art,music,lit,des" and "4 / 5" in await pg.text_content("[data-g=arts] .qn") and await pg.is_visible("[data-sub=art]")); await pg.click("#qPickGo"); ok("questions come from it",await E("[...Array(40)].every(()=>{nextQuestion();return ['art','music','lit','des'].includes(curQ()[0])})"))
    ok("bank is well formed",await E("QUIZ.every(q=>q.length===5&&q[2].length===4&&new Set(q[2]).size===4&&q[3]>=0&&q[3]<4&&UI.en.subj[q[0]])&&new Set(QUIZ.map(q=>q[1])).size===QUIZ.length"))
    ok("version matches cache",await E("fetch('sw.js').then(r=>r.text()).then(t=>t.includes('sdb-v'+APP_VERSION+'\"'))"))
    await E("showPage('learn');setSubs(['calc']);setLearn('quiz');learn.gen=null;learn.q=QUIZ.findIndex(q=>q[1].startsWith('∫ 1/(x² − 1)'));learn.picked=null;drawLearn()")
    ok("no steps before answering",not await pg.is_visible("#qSteps"))
    w=await E("(QUIZ[learn.q][3]+1)%4"); await pg.click(f"#qOpts [data-opt='{w}']"); ok("wrong opens step 1",await pg.locator("#qStepList li").count()==1)
    n=await E("STEPS[curQ()[1]].length")
    for i in range(n-1): await pg.click("#qStepBtn")
    ok("one step per tap, then done",await pg.locator("#qStepList li").count()==n and not await pg.is_visible("#qStepBtn")); await pg.wait_for_timeout(500)
    ok("no sideways scroll",await E("document.documentElement.scrollWidth<=innerWidth")); await E("document.querySelector('#qText').scrollIntoView()"); await pg.screenshot(path="steps.png")
    await pg.click("#qNext"); ok("next resets",not await pg.is_visible("#qSteps"))
    await E("setSubs(['calc']);startExam(20);submitExam()"); print("review folds",await pg.locator(".exrev .fold").count()); await pg.locator(".exrev .fold summary").first.click(); await pg.locator(".exrev .fold").first.scroll_into_view_if_needed(); await pg.wait_for_timeout(300); await pg.screenshot(path="review.png")
    await E("exam=null;saveExam();drawLearn()"); await E("nextQuestion()")
    ok("endless calculus: only calculus, always with steps",await E("[...Array(80)].every(()=>{nextQuestion();return curQ()[0]==='calc'&&stepsOf(curQ()).length>2})"))
    await E("learn.gen=qgList[qgList.length-3]();while(!learn.gen||!learn.gen[1].includes('relative'))learn.gen=qgList[Math.floor(Math.random()*qgList.length)]();learn.picked=(learn.gen[3]+1)%4;learn.step=null;drawLearn();learn.step=9;drawLearn();scrollTo(0,0)"); await pg.wait_for_timeout(500); await pg.screenshot(path="endcalc.png")
    await E("startExam(10)"); ok("endless calculus exam",await E("exam.qs.length===10&&exam.qs.every(x=>x.q[0]==='calc')")); await E("exam=null;saveExam();drawLearn()")
    ok("words are well formed",await E("WORDS.every(w=>w.length===4&&w.every(Boolean))&&new Set(WORDS.map(w=>w[0])).size===WORDS.length"))
    ok("endless English: blank fits, options share a part of speech",await E("(()=>{setSubs(['en']);for(let i=0;i<400;i++){nextQuestion();const q=curQ();if(q[0]!=='en'||new Set(q[2]).size!==4)return false;if(q[1].includes('___')&&q[4].includes(' means ')&&WORDS.some(x=>x[0]===q[2][q[3]])){const by=w=>WORDS.find(x=>x[0]===w);const a=by(q[2][q[3]]);if(!q[1].includes(a[2])||q[2].some(o=>by(o)[1]!==a[1]))return false}}return true})()"))
    ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
