from base import *
import threading,time,functools,http.server
# the question bank arrives after the first page; a crawling connection opens the saved copy
bad=[]; slow={"s":0}
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self): time.sleep(slow["s"]); super().do_GET()
    def log_message(self,*a): pass
async def main():
  async with async_playwright() as p:
    async def page(mode,init=None):
        b,c=await ctx(p,lang="en-US"); gate=asyncio.Event(); st={"fail":mode=="fail","n":0}
        async def r(route):
            st["n"]+=1
            if st["fail"]: await route.abort(); return
            if mode=="late": await gate.wait()
            await route.continue_()
        await c.route("**/quiz.js",r)
        if init: await c.add_init_script(init)
        pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); await pg.goto("http://localhost:8766/index.html",wait_until="commit"); await pg.wait_for_selector("#city:not(:empty)"); return b,pg,gate,st,errs
    b,pg,g,st,errs=await page("now"); E=pg.evaluate; await pg.wait_for_function("bankReady")
    ok("QUIZ_N matches the file",await E("SDB_QUIZ.length===QUIZ_N&&QUIZ.length===QUIZ_N&&QUIZ.every(q=>q[0]&&q[1]&&q[2].length===4&&new Set(q[2]).size===4&&q[2][q[3]]!==undefined)"),await E("[SDB_QUIZ.length,QUIZ_N]"))
    ok("no question twice, steps belong to questions",await E("new Set(QUIZ.map(q=>q[1])).size===QUIZ.length&&Object.keys(STEPS).every(k=>QUIZ.some(q=>q[1]===k))")); ok("asked for once",st["n"]==1,st["n"]); await b.close()
    # late bank, with a mistake, an own question and a chosen subject already saved
    own='{"cities":[],"companies":[],"words":[],"quiz":[{"id":"q1","subject":"cs","question":"Mine?","o0":"a","o1":"b","o2":"c","o3":"d","answer":"1","exp":"x"}]}'
    b,pg,g,st,errs=await page("late",f"if(!localStorage.getItem('z')){{localStorage.setItem('z','1');localStorage.setItem('sdb.custom',{json.dumps(own)});localStorage.setItem('sdb.quizBase','778');localStorage.setItem('sdb.wrong','[5,778]');localStorage.setItem('sdb.qsubs','[\"hist\"]')}}"); E=pg.evaluate
    ok("first page is complete before the bank",await pg.is_visible("#hub") and not await E("bankReady"))
    await E("showPage('learn');setLearn('quiz')"); await pg.wait_for_timeout(500); ok("waiting: no empty buttons",not await pg.is_visible("#qOpts") and await pg.is_disabled("#qNext") and await E("$('qMain').getAttribute('aria-busy')==='true'"))
    await E("nextQuestion()"); await pg.wait_for_timeout(200); ok("chosen subject kept while waiting",await E("learn.subs.join()==='hist'")); g.set(); await pg.wait_for_function("bankReady"); await pg.wait_for_timeout(300)
    ok("then the question shows",await pg.locator("#qOpts .opt").count()==4 and await pg.is_visible("#qOpts") and await E("QUIZ[learn.q][0]==='hist'")); ok("mistakes and own question keep their place",await E("wrongs.join()==='5,778'&&QUIZ[778][1]==='Mine?'&&QUIZ[5][1]===SDB_QUIZ[5][1]"))
    ok("no errors",not errs,errs); await b.close()
    # bank can't be fetched, then can
    b,pg,g,st,errs=await page("fail"); E=pg.evaluate; await pg.wait_for_timeout(500); await E("showPage('learn');setLearn('quiz');setSubs(['hist']);nextQuestion()"); await pg.wait_for_timeout(400)
    ok("not reachable: back to choosing, choice kept",await pg.is_visible("#qPick") and await E("learn.subs.join()==='hist'")); await E("setSubs(['arith']);nextQuestion()"); await pg.wait_for_timeout(400); ok("made-up questions still work",await pg.locator("#qOpts .opt").count()==4 and await pg.is_visible("#qOpts"))
    st["fail"]=False; await E("setSubs(['hist']);nextQuestion()"); await pg.wait_for_function("bankReady"); await pg.wait_for_timeout(200); ok("works once it is reachable",await E("QUIZ[learn.q][0]==='hist'") and await pg.is_visible("#qOpts")); await E("startExam(10)"); ok("exam starts",await E("exam.qs.length===10")); ok("no errors",not errs,errs); await b.close()
    # crawling connection
    srv=http.server.ThreadingHTTPServer(("127.0.0.1",8767),functools.partial(H,directory="..")); threading.Thread(target=srv.serve_forever,daemon=True).start()
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); c=await b.new_context(); pg=await c.new_page(); u="http://localhost:8767/"
    await pg.goto(u); await pg.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready)"); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(800)
    async def t():
        a=time.time(); await pg.goto(u,wait_until="commit"); await pg.wait_for_selector("#city:not(:empty)"); return round(time.time()-a,1)
    n=await t(); slow["s"]=9; s=await t(); ok("server needs 9 s: page opens from the saved copy",s<5,[n,s]); slow["s"]=0; await pg.wait_for_timeout(9500); n=await t(); ok("quick again when the connection is",n<2,n)
    await b.close(); srv.shutdown(); print("FAILED",bad)
asyncio.run(main())
