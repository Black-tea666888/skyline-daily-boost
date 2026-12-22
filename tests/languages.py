from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
SHAPE="""(l)=>{const miss=[];const walk=(a,b,p)=>{for(const k of Object.keys(a)){const q=p+'.'+k;if(typeof a[k]!==typeof b[k]||Array.isArray(a[k])!==Array.isArray(b[k]))miss.push(q);else if(a[k]&&typeof a[k]==='object')walk(a[k],b[k],q);else if(typeof a[k]==='function'&&a[k].length!==b[k].length)miss.push(q+'()')}};walk(UI.en,l==='es'?{...UI.en&&{},...SDB_ES.ui}:UI[l],l);return miss}"""
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p,360,740,"es-MX"); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; U="http://localhost:8766/index.html"
    await pg.goto(U); await pg.wait_for_timeout(700)
    ok("Spanish browser gets Spanish",await E("lang==='es'&&document.documentElement.lang==='es'"),await pg.text_content("#btn"))
    for l in ["es","zh"]: m=await E(SHAPE,l); ok("every interface string exists in "+l,m in ([],["zh.rTimeL"][:0]),m)
    ok("cities, companies, quotes all translated",await E("cities.every(c=>SDB_ES.cities[c.en.name]?.length===3)&&companies.every(c=>SDB_ES.companies[c.id]?.length===3)&&SDB_ES.quotes.length===quotes.length&&quotes.every(q=>q.zh&&q.en&&q.es)"))
    same=await E("Object.keys(UI.en).filter(k=>typeof UI.en[k]==='string'&&UI.en[k]===UI.es[k])"); ok("few strings identical to English",set(same)<={"title","fS","fM","fL","fXL","auto","min","hrs","wxNA","lang"},same)
    for q,js in [("today","cityMore.open=true"),("focus","soundBox.open=true"),("words","showPage('learn');setLearn('words')"),("pick","setLearn('quiz')"),("quiz","setSubs(['num','prog','ds']);nextQuestion()"),("exam","startExam(10)"),("me","exam=null;saveExam();showPage('me')"),("stats","$('tabStats').click()"),("remind","$('tabRemind').click()"),("settings","$('setBtn').click()")]:
        if q in ("today","focus"): await E(f"showPage('{q}')")
        await E("()=>{"+js+"}"); await pg.wait_for_timeout(800); await pg.screenshot(path=f"es-{q}.png")
        o=await E("[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('button,summary,.fact')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+1&&!e.matches('.qsubs')).map(e=>e.id||e.textContent.trim().slice(0,24))]"); ok("fits: "+q,o[0]<=0 and not o[1],o)
    await pg.click("[data-lang=en]"); ok("switch to English",await E("lang==='en'")); await pg.keyboard.press("Escape")
    await E("document.activeElement.blur()"); seq=[]
    for _ in range(3): await pg.keyboard.press("l"); seq.append(await E("lang"))
    ok("L cycles all three",sorted(seq)==["en","es","zh"],seq)
    # still works without the file
    await c.route("**/lang-es.js",lambda r:r.fulfill(status=404,body="")); await E("localStorage.setItem('sdb.lang','\"es\"')"); await pg.goto(U); await pg.wait_for_timeout(600); ok("falls back without the file",await E("lang==='en'&&LANGS.length===2"))
    ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
