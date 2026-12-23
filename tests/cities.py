from base import *
import zoneinfo
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; U="http://localhost:8766/index.html"
    await pg.goto(U); await pg.wait_for_timeout(600)
    cs=await E("cities.map((c,i)=>[c.en.name,c.zh.name,c.tz,GEO[i][0],GEO[i][1],c.en.geo,c.zh.geo,(c.news||[]).every(n=>n[1].startsWith('https://'))])")
    ok("every city is complete",all(all(x[:3]) and abs(x[3])<=90 and abs(x[4])<=180 and x[5] and x[6] and x[7] for x in cs) and len({x[0] for x in cs})==len(cs),len(cs))
    ok("time zones exist",all(x[2] in zoneinfo.available_timezones() for x in cs))
    ok("every city draws",await E("cities.every((c,i)=>{go({...current(),city:i});return document.getElementById('city').textContent===c.en.name&&!/undefined|NaN/.test(document.querySelector('.todaycard').innerText)})"))
    r=await E("(()=>{const out=[];for(const [n,k] of [[quotes.length,'quote'],[cities.length,'city'],[companies.length,'company']]){const s=dayNumber(new Date()),st=Math.ceil(s/n)*n;const run=[...Array(n)].map((_,i)=>dailyPick(n,k,st+i));let twice=0;for(let d=s;d<s+3000;d++)if(dailyPick(n,k,d)===dailyPick(n,k,d+1))twice++;out.push([n,new Set(run).size,twice])}return out})()")
    ok("daily picks show everything before repeating, never twice in a row",all(a==b and t==0 for a,b,t in r),r)
    await E("Promise.all(LANGS.map(loadPack))")
    ok("quotes are unique in every language",await E("LANGS.every(l=>new Set(quotes.map(q=>q[l])).size===quotes.length)"),await E("quotes.length"))
    # a pinned city of your own keeps its place when the built-in list grows
    await E("(()=>{store.set('sdb.custom',{...custom,cities:[{id:'c1',name:'My Town',desc:'A small town',tz:'Asia/Taipei',tags:'a',lat:'25',lon:'121'}]});store.set('sdb.cityBase',39);store.set('sdb.pin',39)})()"); await pg.reload(); await pg.wait_for_timeout(600)
    ok("own pinned city survives new built-ins",await pg.text_content("#city")=="My Town",await pg.text_content("#city"))
    for n in ["Rio de Janeiro","Ho Chi Minh City","Nairobi"]:
        await E("n=>go({...current(),city:cities.findIndex(c=>c.en.name===n)})",n); await pg.wait_for_timeout(900); await pg.screenshot(path="city-"+n.split()[0]+".png")
        ok("fits "+n,await E("document.documentElement.scrollWidth<=innerWidth"))
    ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
