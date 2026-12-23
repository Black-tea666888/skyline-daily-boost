from base import *
# the 3D city: drawn, different per city and time, follows quick changes, falls back to the flat skyline
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
SIG="(()=>{const o=document.createElement('canvas');o.width=24;o.height=24;const x=o.getContext('2d');for(const i of ['skyc','l1','l2']){const c=$(i).lastElementChild;if(!c)return '';x.drawImage(c,0,0,24,24)}return [...x.getImageData(0,0,24,24).data].join()})()"
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; done="()=>['skyc','l1','l2'].every(i=>$(i).children.length===1&&getComputedStyle($(i).lastChild).opacity==='1')"
    await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_function(done,timeout=20000); await E("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); seen={}
    for per in ["day","dusk","night","dawn"]:
        for ci in [0,1,4,12,24,37]:
            await E("([p,i])=>{periodOf=()=>p;current().city=i;paintScene(current())}",[per,ci]); await pg.wait_for_timeout(500); await pg.wait_for_function(done,timeout=20000); await pg.wait_for_timeout(1000); await pg.wait_for_function(done,timeout=20000); seen[(per,ci)]=await E(SIG)
    ok("24 different scenes",len(set(seen.values()))==24 and all(seen.values()),len(set(seen.values())))
    lum=lambda k: sum(int(v) for i,v in enumerate(seen[k].split(',')) if i%4!=3)
    ok("night is darker than day",lum(("night",12))<lum(("day",12))*.6)
    for i in [3,8,12]: await E("i=>{current().city=i;periodOf=()=>'dawn';paintScene(current())}",i)
    await pg.wait_for_timeout(2500); await pg.wait_for_function(done); ok("quick changes end on the last city",await E(SIG)==seen[("dawn",12)])
    await pg.set_viewport_size({"width":844,"height":390}); await pg.wait_for_timeout(2500); ok("redrawn after turning the phone",await E("Math.abs($('l1').lastChild.width/$('l1').lastChild.height-$('l1').offsetWidth/$('l1').offsetHeight)<.02")); await pg.set_viewport_size({"width":390,"height":844})
    ok("no errors",not errs,errs)
    q=await c.new_page(); er=[]; q.on("pageerror",lambda e:er.append(str(e))); await q.add_init_script("window.Worker=function(){throw 1}"); await q.goto("http://localhost:8766/index.html"); await q.wait_for_function(done,timeout=30000); await q.evaluate("(()=>{periodOf=()=>'day';current().city=12;paintScene(current())})()"); await q.wait_for_timeout(3500); await q.wait_for_function(done,timeout=30000); ok("same picture without a worker",await q.evaluate(SIG)==seen[("day",12)] and not er,er); await q.close()
    q=await c.new_page(); er=[]; q.on("pageerror",lambda e:er.append(str(e))); await q.route("**/scene.js",lambda r:r.abort()); await q.goto("http://localhost:8766/index.html"); await q.wait_for_timeout(900)
    ok("without scene.js the flat skyline shows",await q.locator("#l1 svg").count()==1 and not er,er); await b.close(); print("FAILED",bad)
asyncio.run(main())
