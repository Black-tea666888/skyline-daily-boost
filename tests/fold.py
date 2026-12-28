from base import *
# folding away what covers the view: today's card, and the menu while scrolling. Each fold says how to get it back
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate; W=pg.wait_for_timeout
    await pg.goto("http://localhost:8766/index.html"); await W(900); vis=lambda q: pg.is_visible(q)
    top=lambda: E("document.querySelector('.todaycard').getBoundingClientRect().top")
    ok("card starts open",await vis("#hub") and await pg.get_attribute("#peekBtn","aria-expanded")=="true" and (await pg.text_content("#peekBtn")).strip()=="See the city")
    await pg.click("#peekBtn"); await W(600)
    ok("folded: over half the screen is city",await top()>422 and not await vis("#hub") and not await vis("#quote"),await top())
    ok("folded: says how to open it",await vis("#peekBack") and (await pg.text_content("#peekBtn")).strip()=="Open" and await pg.get_attribute("#peekBtn","aria-expanded")=="false")
    ok("card stays above the menu, page does not scroll",await E("document.querySelector('.todaycard').getBoundingClientRect().bottom<=$('bnav').getBoundingClientRect().top&&document.documentElement.scrollHeight<=innerHeight+1"))
    n=await pg.text_content("#city"); await pg.click("#btn"); await W(700); ok("another city while folded",await pg.text_content("#city")!=n and not await vis("#hub"))
    await E("window.D=[];window.City3D={drag:(x,y,v)=>D.push(x),view:v=>window.V=v,look(){},wake(){},scroll(){},city(){},set(){}}")
    await pg.mouse.move(200,200); await pg.mouse.down(); await pg.mouse.move(120,205,steps=4); await pg.mouse.up(); ok("dragging the picture turns the city",await E("D.reduce((a,b)=>a+b,0)")<=-70 and await E("getSelection().toString()")=="")
    await E("D.length=0"); r=await E("(()=>{const q=$('city').getBoundingClientRect();return [q.left+10,q.top+10]})()"); await pg.mouse.move(*r); await pg.mouse.down(); await pg.mouse.move(r[0]+60,r[1],steps=3); await pg.mouse.up(); ok("dragging the card does not",await E("D.length")==0)
    await pg.reload(); await W(900); ok("remembered",not await vis("#hub") and await vis("#peekBtn")); await pg.click("#bnav [data-page=learn]"); await W(600); ok("other pages are not folded",await vis("#lSeg")); await pg.click("#bnav [data-page=today]"); await W(500)
    await pg.focus("#peekBtn"); await pg.keyboard.press("Enter"); await W(600); ok("opens again with the keyboard",await vis("#hub") and await vis("#quote") and not await vis("#peekHint"))
    # menu
    min_=lambda: E("document.body.classList.contains('navmin')")
    await pg.set_viewport_size({"width":390,"height":568}); await pg.click("#bnav [data-page=me]"); await W(500); await E("$('tabStats').click()"); await W(400); room=await E("document.documentElement.scrollHeight-innerHeight"); ok("page is long enough to try",room>300,room)
    await pg.mouse.move(200,400); await pg.mouse.wheel(0,120); await W(700); ok("scrolling down: menu steps aside, labelled button stays",await min_() and not await vis("#bnav") and await vis("#navPill") and "Menu" in await pg.text_content("#navPill"))
    ok("button is big enough",await E("(()=>{const q=$('navPill').getBoundingClientRect();return q.height>=44&&q.width>=44&&q.bottom<=innerHeight})()"))
    await pg.click("#navPill"); await W(500); ok("tapping it brings the menu back",not await min_() and await vis("#bnav") and not await vis("#navPill"))
    await E("scrollTo(0,0)"); await W(300); await pg.mouse.wheel(0,200); await W(600); a=await min_(); await pg.mouse.wheel(0,-60); await W(600); ok("scrolling up brings it back",a and not await min_())
    for q in ["today","focus","learn","me"]:
        await E("q=>showPage(q)",q); await W(400); await E("scrollTo(0,document.documentElement.scrollHeight)"); await W(600); r=await E("[navIsMin(),Math.round($('bnav').getBoundingClientRect().top-Math.max(...[...document.querySelectorAll('.card,.panel,#appVer,#hint')].filter(e=>e.offsetHeight).map(e=>e.getBoundingClientRect().bottom)))]"); ok(f"at the end of {q} the menu is back and covers nothing",not r[0] and r[1]>=0,r)
    await E("showPage('me');scrollTo(0,0)"); await W(300); await pg.mouse.wheel(0,150); await W(500); await E("showPage('learn')"); await W(500); ok("a new page starts with the menu",await vis("#bnav"))
    await E("showPage('focus')"); await W(400); await pg.click("#tStart"); await E("document.body.classList.add('navmin');drawPill()"); await W(1300); ok("button shows the running time",":" in await pg.text_content("#navPill"),await pg.text_content("#navPill")); await E("navMin(false);startPause()")
    # nothing important stays under the menu
    for h in [844,667,568]:
        await pg.set_viewport_size({"width":390 if h>600 else 320,"height":h})
        r=await E("""(async()=>{const o=[];for(const s of ['calc','net','phys']){showPage('learn');setSubs([s]);setLearn('quiz');for(let k=0;k<4;k++){learn.gen=gensFor(s)[k%gensFor(s).length]();if(!learn.gen)continue;learn.picked=null;learn.step=null;drawLearn();scrollTo(0,0);await new Promise(f=>setTimeout(f,60));
          const wrong=(learn.gen[3]+1)%4;document.querySelector(`#qOpts [data-opt="${wrong}"]`).click();await new Promise(f=>setTimeout(f,900));const lim=()=>navIsMin()?innerHeight-52:$('bnav').getBoundingClientRect().top,q=$('qNext').getBoundingClientRect(),t=$('qText').getBoundingClientRect();
          if(q.bottom>lim()&&t.top>30)o.push([s,k,Math.round(q.bottom),Math.round(lim()),Math.round(t.top)])}}return o})()"""); ok(f"after an answer Next is not covered, {h}",not r,r)
    # small screens and every language
    for w in [320,390]:
        await pg.set_viewport_size({"width":w,"height":640})
        for l in ["es","ja","zh","en"]:
            r=await E("""async l=>{await toggleLang(l);showPage('today');const o=[];for(const v of [false,true]){peek=v;drawPeek();await new Promise(f=>setTimeout(f,120));const t=document.querySelector('.todaycard .top'),q=$('peekBtn').getBoundingClientRect(),c=document.querySelector('.todaycard').getBoundingClientRect();
              if(document.documentElement.scrollWidth>innerWidth||t.scrollWidth>t.clientWidth+1||q.right>c.right-8||q.height>48||(v&&c.top<120))o.push([v,q.right,c.right,q.height,c.top])}peek=false;drawPeek();return o}""",l); ok(f"fits {w} {l}",not r,r)
    ok("no errors",not errs,errs[:3]); await b.close(); print("FAILED",bad)
asyncio.run(main())
