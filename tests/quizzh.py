from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p,lang="zh-TW"); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate
    await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_function("window.SDB_QZ")
    ok("every translation belongs to a question, with four different options",await E("Object.entries(SDB_QZ).every(([k,z])=>QUIZ.some(q=>q[1]===k)&&z.length===3&&z[1].length===4&&new Set(z[1]).size===4&&z[0]&&z[2])"),await E("Object.keys(SDB_QZ).length"))
    ok("worked steps are in Chinese too",not (r:=await E("QUIZ.filter(q=>q[0]!=='en'&&stepsOf(q)).flatMap(q=>inLang(q)[5]).filter(x=>/[A-Za-z]{4,}|\\b(is|and|or|so|the|of|to)\\b/.test(x.replace(/arc(tan|sin)|NAND/g,'')))")),r)
    ok("questions without steps show no empty steps",await E("QUIZ.filter(q=>!stepsOf(q)).every(q=>!stepsOf(inLang(q)))"))
    ok("whole subjects are translated",not (r:=await E("QUIZ.filter(q=>['hist','geo','body','nutri','phys','chem','bio','astro','earth','money','psych','law','civ','sport','art','music','film','lit','biz','phil','relig','ling','des','eng','acct','ai','sec','net','db','prog','num','ds','arch','logic','arith','alg','stat','calc'].includes(q[0])&&!Object.hasOwn(SDB_QZ,q[1])).map(q=>q[1])")),r)
    await E("showPage('learn');setSubs(['hist']);setLearn('quiz');learn.gen=null;learn.q=QUIZ.findIndex(q=>q[1].startsWith('Which empire built'));learn.picked=null;drawLearn()")
    ok("question shows in Chinese",(await pg.text_content("#qText"))=="馬丘比丘是哪個帝國建造的？")
    ids="[...document.querySelectorAll('#qOpts .opt')].map(x=>x.dataset.opt).join()"
    o=await E(ids); await pg.click("#qLang"); ok("one tap to English, options stay in place",(await pg.text_content("#qText")).startswith("Which empire") and o==await E(ids))
    await pg.reload(); await pg.wait_for_function("window.SDB_QZ"); ok("choice is remembered",await E("qEnglish===true"))
    await E("showPage('learn');setSubs(['hist']);setLearn('quiz');learn.gen=null;learn.q=QUIZ.findIndex(q=>q[1].startsWith('Which empire built'));learn.picked=null;drawLearn()"); await pg.click("#qLang")
    await pg.click("#qOpts [data-opt='0']"); ok("answer and explanation in Chinese","安地斯" in await pg.text_content("#qExp") and await pg.locator("#qOpts .right").count()==1); await pg.wait_for_timeout(500); await pg.screenshot(path="quizzh.png")
    await E("setSubs(['phys']);learn.gen=null;learn.q=QUIZ.findIndex(q=>q[1].startsWith('A 2 kg object'));learn.picked=null;drawLearn()"); await pg.click("#qOpts [data-opt='0']"); ok("worked steps still there",await pg.is_visible("#qSteps"))
    await E("setSubs(['en']);nextQuestion()"); ok("no switch without a translation",not await pg.is_visible("#qLang"))
    ok("made-up questions are translated too",not (r:=await E("['geo','phys','chem','money','net','prog','num','ds','arch','logic','arith','alg','stat','calc'].flatMap(k=>gensFor(k)).flatMap(g=>{const o=[];for(let i=0;i<1200;i++){const q=g();if(!q)continue;const z=SDB_QG(q);if(!z||new Set(z[1]).size!==4||/[A-Za-z]{4,}/.test((z[0]+z[2]).replace(/range|sum|IPv4|Python|push|enqueue|dequeue/g,''))||z[1].some(x=>x==null)||(z[3]||[]).some(x=>/[A-Za-z]{4,}/.test(x.replace(/range|sum|push|enqueue|dequeue/g,''))))o.push(q[1])}return o}).slice(0,5)")),r)
    ok("sums say x, not 1x",not (r:=await E("['calc','alg'].flatMap(gensFor).flatMap(g=>{const o=[];for(let i=0;i<1500;i++){const q=g();if(q&&/(^|[^\\d.])1x/.test(JSON.stringify(q)))o.push(q)}return o}).slice(0,3)")),r)
    ok("every capital and country has its own name",await E("(()=>{const f=(q,o)=>SDB_QG(['geo',q,o,0,'']);const s=CAPITALS.map(([n,c])=>f(`What is the capital of ${n}?`,[c,c,c,c]));return s.every(Boolean)&&new Set(s.map(z=>z[0])).size===CAPITALS.length&&new Set(s.map(z=>z[1][0])).size===CAPITALS.length})()"))
    await E("setSubs(['hist','geo']);startExam(10)"); ok("exam in Chinese",await E("exam.qs.every(x=>/[\\u4e00-\\u9fff]/.test(inLang(x.q)[1]))&&/[\\u4e00-\\u9fff]/.test(document.querySelector('[data-exopt]').closest('.opts').previousElementSibling.textContent)"))
    await E("exam.qs.forEach(x=>x.a=(x.q[3]+1)%4);submitExam()"); ok("review in Chinese",await E("[...document.querySelectorAll('.exrev > li')].length===10&&[...document.querySelectorAll('.exrev > li > b')].every(x=>/[\\u4e00-\\u9fff]/.test(x.textContent))"))
    await E("exam=null;saveExam();drawLearn()")
    await pg.set_viewport_size({"width":320,"height":640}); ok("every Chinese question fits a small phone",not (r:=await E("Object.keys(SDB_QZ).filter(k=>{learn.gen=null;learn.q=QUIZ.findIndex(q=>q[1]===k);learn.picked=0;drawLearn();return document.documentElement.scrollWidth>innerWidth||[...document.querySelectorAll('#qOpts .opt,.qhead')].some(x=>x.scrollWidth>x.clientWidth+1)})")),r)
    await E("toggleLang('ja')"); await pg.wait_for_function("lang==='ja'"); await E("learn.q=QUIZ.findIndex(q=>q[0]==='hist');learn.gen=null;learn.picked=null;drawLearn()"); ok("other languages unchanged",(await pg.text_content("#qText")).startswith("Which civil") and not await pg.is_visible("#qLang"))
    ok("no errors",not errs,errs); await b.close()
    b,c=await ctx(p,lang="en-US"); pg=await c.new_page(); await pg.goto("http://localhost:8766/index.html"); await pg.evaluate("showPage('learn');setLearn('quiz')"); await pg.wait_for_timeout(500); ok("not downloaded for others",await pg.evaluate("!window.SDB_QZ")); await b.close()
    print("FAILED",bad)
asyncio.run(main())
