from base import *
# the live 3D city: starts, changes city and view, drag, rests when idle, can be switched off, falls back if the graphics chip fails
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
CON="""async()=>{const load=async u=>{const i=new Image();i.src=u;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);return x};
 const x=await load(makeCard({eyebrow:'',title:'',lines:[]})),L=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};let w=99,t=new Set();for(let a=150;a<880;a+=40)for(let b=430;b<900;b+=30){const d=x.getImageData(a,b,1,1).data;w=Math.min(w,1.05/(.2126*L(d[0])+.7152*L(d[1])+.0722*L(d[2])+.05))}for(let a=0;a<1080;a+=20)t.add([...x.getImageData(a,1100,1,1).data].join());return [+w.toFixed(2),t.size]}"""
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p,live=True); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("console",lambda m:errs.append(m.text) if "unavailable: " in m.text and "3D" in m.text else None); E=pg.evaluate; I=lambda:E("City3D.info"); W=pg.wait_for_timeout
    await pg.goto("http://localhost:8766/index.html"); await W(6500); await E("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); i=await I()
    ok("starts",await E("City3D.on&&document.body.classList.contains('live3d')") and i["frames"]>5 and i["grow"]==1 and i["tris"]>9000,i)
    await W(1000); j=await I(); ok("keeps moving, unless the device is too slow",j["frames"]>i["frames"]+3 or (j["still"] and j["q"]<.6),j["frames"]-i["frames"])
    seen=set()
    for n in ["Paris","Sydney","San Francisco","Denver","Miami","Dubai","London","Washington"]:
        r=await E("n=>{const i=cities.findIndex(c=>c.en.name===n);if(i<0)return null;current().city=i;paintScene(current());return cities[i].sky.seed}",n)
        if r is None: continue
        await W(4200); k=await I(); seen.add((k["showing"].split(',')[0],k["tris"])); ok("city "+n,k["showing"].startswith(str(r)+",") and k["grow"]==1 and k["cars"]>90,k["tris"])
    # changing city never leaves an empty ground for long
    e=await E("""async()=>{let empty=0,l=performance.now();current().city=cities.findIndex(c=>c.en.name==='Tokyo');paintScene(current());const t0=l;while(performance.now()-t0<6000){await new Promise(r=>setTimeout(r,30));const n=performance.now();if(City3D.info.grow<.05)empty+=n-l;l=n}return [Math.round(empty),City3D.info.grow]}"""); ok("old city stays until the new one is ready",e[0]<1300 and e[1]==1,e)
    ok("cities differ",len(seen)>=6)
    for n in ["Paris","Dubai","Sydney"]: await E("n=>{current().city=cities.findIndex(c=>c.en.name===n);paintScene(current())}",n)
    await W(3500); ok("quick changes end on the last city",(await I())["showing"].startswith(str(await E("cities.find(c=>c.en.name==='Sydney').sky.seed"))+",") and (await I())["shore"]==352 and (await I())["grow"]==1)
    await pg.click("#bnav [data-page=me]"); await W(2600); ok("each page has its own view",(await I())["cam"][1]>190)
    await E("enterZen()"); await W(1500); await pg.mouse.move(300,650); await pg.mouse.down(); await pg.mouse.move(200,660,steps=6); y=(await I())["yaw"]; await pg.mouse.up(); ok("drag looks around",y>.12,y)
    await E("exitZen()"); await W(2500); ok("view returns",abs((await I())["yaw"])<.02 and (await I())["page"]=="me")
    for per in ["day","dusk","night","dawn"]:
        await E("p=>{periodOf=()=>p;paintScene(current())}",per); await W(2200); r=await E(CON); ok("share image "+per,r[0]>=4.5 and r[1]>12,r)
    # real weather changes the city
    await E("loadWeather=()=>new Promise(()=>{});0"); seen=set()
    for code,want in [(0,dict(grey=0,rain=0,snow=0,mist=0)),(3,dict(grey=.85)),(63,dict(rain=.7,grey=1)),(73,dict(snow=1)),(45,dict(mist=1)),(95,dict(rain=1,storm=1))]:
        await E("c=>{periodOf=()=>'day';const g=GEO[current().city];wxCache[wxKey(g)]={t:9,code:c,isDay:true,at:Date.now()};paintScene(current())}",code); await W(3800); i=await I(); r=await E(CON); seen.add(await E("City3D.snap(60,120,.56).toDataURL()")); ok(f"weather {code}",all(abs(i["wx"][k]-v)<.01 for k,v in want.items()) and (i["wet"]>.9)==(want.get("rain",0)>0) and r[0]>=4.5 and await E("$('weather').children.length===0"),[i["wx"],r[0]])
    ok("six different skies",len(seen)==6)
    # glow: night lights add light around them, and the graphics chip reports no mistakes
    g=await E("""()=>{periodOf=()=>'night';City3D.weather({});const c=City3D.snap(390,844,.56).getContext('2d').getImageData(0,0,390,844).data;let s=0;for(let i=0;i<c.length;i+=4)s+=c[i]+c[i+1]+c[i+2];return [Math.round(s/c.length*4/3),document.querySelector('#city3d').getContext('webgl2').getError()]}"""); ok("picture is lit and clean",g[0]>15 and g[1]==0,g)
    await W(64500); i=await I(); await W(2500); j=await I(); ok("rests when nobody is there",j["frames"]==i["frames"],[i["frames"],j["frames"]]); await pg.mouse.click(5,5); await W(900); ok("wakes on touch",(await I())["frames"]>j["frames"])
    await E("setPref('live','off')"); await W(3000); ok("can be switched off",await E("!City3D.on&&!document.body.classList.contains('live3d')&&!$('city3d')&&$('l1').children.length>0"))
    await E("setPref('live','on')"); await W(3500); ok("and on again",await E("City3D.on&&document.querySelectorAll('#city3d').length===1"))
    await E("document.querySelector('#city3d').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()"); await W(3500); ok("falls back to the still city",await E("!document.body.classList.contains('live3d')&&$('l1').querySelector('canvas')!==null"))
    ok("no errors",not errs,errs[:3]); await b.close()
    b,c=await ctx(p,live=True,motion="reduce"); pg=await c.new_page(); await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(2500); a=await pg.evaluate("City3D.info.frames"); await pg.wait_for_timeout(1500); z=await pg.evaluate("City3D.info.frames"); ok("reduced motion: drawn, not animated",a>0 and a==z,[a,z])
    # building a city must not hold up the page (drawing left out, processor slowed 4 times)
    await pg.evaluate("(()=>{const g=WebGL2RenderingContext.prototype;g.drawArrays=g.drawArraysInstanced=()=>{};window.LT=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>LT.push(Math.round(e.duration)))).observe({type:'longtask'})})()"); s=await c.new_cdp_session(pg); await s.send("Emulation.setCPUThrottlingRate",{"rate":4})
    r=await pg.evaluate("(async()=>{for(const i of [3,9,15]){current().city=i;paintScene(current());await new Promise(q=>setTimeout(q,2500))}return LT})()"); ok("building a city never blocks for 120 ms",max(r+[0])<120,r); await b.close(); print("FAILED",bad)
asyncio.run(main())
