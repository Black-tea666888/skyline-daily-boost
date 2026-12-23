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
    for per in ["day","dusk","night","dawn"]: # share image: 3D city, and white text at 4.5 to 1 on the panel
        await E("p=>{periodOf=()=>p;paintScene(current())}",per); await pg.wait_for_timeout(1600); await pg.wait_for_function(done)
        r=await E("""async()=>{const load=async u=>{const i=new Image();i.src=u;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);return x};
          const x=await load(makeCard({eyebrow:'',title:'',lines:[]})),L=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};let w=99;for(let a=150;a<880;a+=40)for(let b=430;b<900;b+=30){const d=x.getImageData(a,b,1,1).data;w=Math.min(w,1.05/(.2126*L(d[0])+.7152*L(d[1])+.0722*L(d[2])+.05))}
          const full=makeCard(),s=CityScene.shown;CityScene.shown=null;const flat=makeCard();CityScene.shown=s;return [+w.toFixed(2),full!==flat,x.canvas.width,x.canvas.height]}""")
        ok("share image "+per,r[0]>=4.5 and r[1] and r[2:]==[1080,1350],r)
    await pg.set_viewport_size({"width":844,"height":390}); await pg.wait_for_timeout(2500); ok("redrawn after turning the phone",await E("Math.abs($('l1').lastChild.width/$('l1').lastChild.height-$('l1').offsetWidth/$('l1').offsetHeight)<.02")); await pg.set_viewport_size({"width":390,"height":844})
    ok("no errors",not errs,errs)
    q=await c.new_page(); er=[]; q.on("pageerror",lambda e:er.append(str(e))); await q.add_init_script("window.Worker=function(){throw 1}"); await q.goto("http://localhost:8766/index.html"); await q.wait_for_function(done,timeout=30000); await q.evaluate("(()=>{periodOf=()=>'day';current().city=12;paintScene(current())})()"); await q.wait_for_timeout(3500); await q.wait_for_function(done,timeout=30000); ok("same picture without a worker",await q.evaluate(SIG)==seen[("day",12)] and not er,er); await q.close()
    q=await c.new_page(); er=[]; q.on("pageerror",lambda e:er.append(str(e))); await q.route("**/scene.js",lambda r:r.abort()); await q.goto("http://localhost:8766/index.html"); await q.wait_for_timeout(900)
    ok("without scene.js the flat skyline shows",await q.locator("#l1 svg").count()==1 and not er,er); await b.close(); print("FAILED",bad)
asyncio.run(main())
