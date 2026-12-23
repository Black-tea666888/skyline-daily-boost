from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]); c=await b.new_context(viewport={"width":390,"height":844}); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    await pg.goto("http://localhost:8766/"); await pg.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready)"); await pg.wait_for_timeout(1500)
    await c.set_offline(True); await pg.reload(); await pg.wait_for_timeout(1200)
    ok("opens offline",(await pg.text_content("#city") or "")!=""); await pg.click("#bnav [data-page=learn]"); await pg.click("#lQuiz"); await pg.click("#qGroups details >> nth=2"); await pg.click("[data-sub=chem]"); await pg.click("#qPickGo"); await pg.click("#qOpts .opt >> nth=0"); ok("quiz works offline",await pg.is_visible("#qExp"))
    await pg.click("#bnav [data-page=focus]"); await pg.click("#tStart"); await pg.wait_for_timeout(1200); ok("timer works offline",await pg.text_content("#tNum")!="25:00")
    ok("no broken weather text",await pg.evaluate("!/undefined|NaN/.test(document.body.innerText)")); ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
