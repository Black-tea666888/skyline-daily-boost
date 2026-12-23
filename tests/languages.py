from base import *
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
SHAPE="""(l)=>{const miss=[];const walk=(a,b,p)=>{for(const k of Object.keys(a)){const q=p+'.'+k;if(typeof a[k]!==typeof b[k]||Array.isArray(a[k])!==Array.isArray(b[k]))miss.push(q);else if(a[k]&&typeof a[k]==='object')walk(a[k],b[k],q);else if(typeof a[k]==='function'&&a[k].length!==b[k].length)miss.push(q+'()')}};walk(UI.en,PACKS[l]?PACKS[l].ui:UI[l],l);return miss}"""
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p,360,740,"es-MX"); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; U="http://localhost:8766/index.html"
    await pg.goto(U); await pg.wait_for_timeout(700)
    ok("Spanish browser gets Spanish",await E("lang==='es'&&document.documentElement.lang==='es'"),await pg.text_content("#btn"))
    ok("only the needed language is downloaded",await E("!!window.SDB_ES&&!window.SDB_JA")); await E("loadPack('ja')")
    for l in ["es","ja","zh"]: m=await E(SHAPE,l); ok("every interface string exists in "+l,m==[],m)
    ok("cities, companies, quotes all translated",await E("Object.values(PACKS).every(P=>cities.every(c=>P.cities[c.en.name]?.length===3)&&companies.every(c=>P.companies[c.id]?.length===3)&&P.quotes.length===quotes.length)&&quotes.every(q=>LANGS.every(l=>q[l]))"))
    same=await E("Object.keys(PACKS).flatMap(l=>Object.keys(UI.en).filter(k=>typeof UI.en[k]==='string'&&UI.en[k]===UI[l][k]))"); ok("few strings identical to English",set(same)<={"title","fS","fM","fL","fXL","auto","min","hrs","wxNA","lang"},same)
    for L in ["es","ja"]:
      await E("l=>{$('settings').hidden=true;learn.gen=null;learn.q=0;learn.picked=null;setSubs([]);showPage('today');return toggleLang(l)}",L)
      for q,js in [("today","cityMore.open=true"),("focus","soundBox.open=true"),("words","showPage('learn');setLearn('words')"),("pick","setLearn('quiz')"),("quiz","setSubs(['num','prog','ds']);nextQuestion()"),("exam","startExam(10)"),("me","exam=null;saveExam();showPage('me')"),("stats","$('tabStats').click()"),("remind","$('tabRemind').click()"),("settings","$('setBtn').click()")]:
          if q in ("today","focus"): await E(f"showPage('{q}')")
          await E("()=>{"+js+"}"); await pg.wait_for_timeout(800); await pg.screenshot(path=f"{L}-{q}.png")
          o=await E("[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('button,summary,.fact')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+1&&!e.matches('.qsubs')).map(e=>e.id||e.textContent.trim().slice(0,24))]"); ok(f"fits {L}: {q}",o[0]<=0 and not o[1],o)
    await pg.select_option("#langSel","en"); ok("switch to English",await E("lang==='en'")); await pg.keyboard.press("Escape")
    await E("document.activeElement.blur()"); seq=[]
    for _ in range(4): await pg.keyboard.press("l"); seq.append(await E("lang"))
    ok("L cycles every language",sorted(seq)==["en","es","ja","zh"],seq)
    miss=await E("(()=>{lang='ja';const src=document.documentElement.innerHTML,out=[];for(const c of [0,1,3,45,51,61,71,80,85,95])if(/[A-Za-z]/.test(wxInfo(c,1).text))out.push(c);return [out,locale(),tr(DAYS_ZH,DAYS_EN,[])[1]]})()"); ok("Japanese weather, dates, weekdays",miss==[[],"ja","月"],miss); await E("lang='en'")
    # still works without the file
    await c.route("**/lang-es.js",lambda r:r.fulfill(status=404,body="")); await E("localStorage.setItem('sdb.lang','\"es\"')"); await pg.goto(U); await pg.wait_for_timeout(600); ok("falls back without the file",await E("lang==='en'"))
    ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
