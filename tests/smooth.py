from base import *
# page switching: Back button, hidden charts, pill positions, layout shift
bad=[]
def ok(n,v,i=""):
    print("PASS" if v else "FAIL",n,i); v or bad.append(n)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate
    await pg.goto("about:blank"); await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(900)
    await E("document.querySelectorAll('dialog[open]').forEach(d=>d.close());showPage('today')")
    go=lambda q: pg.click(f"#bnav [data-page={q}]"); P=lambda: E("page"); w=lambda: pg.wait_for_timeout(500)
    for q in ["focus","learn","me"]: await go(q); await w(); ok("open "+q,await P()==q)
    await pg.go_back(); await w(); ok("Back goes to Today, once",await P()=="today" and "index.html" in pg.url)
    await pg.go_forward(); await w(); ok("Forward returns",await P()=="me")
    await go("today"); await w(); await pg.go_back(); await w(); ok("Back on Today leaves",pg.url=="about:blank",pg.url)
    await pg.go_forward(); await pg.wait_for_timeout(900); await go("learn"); await w(); await go("today"); await go("focus"); await w(); ok("fast taps keep the last page",await P()=="focus"); await pg.go_back(); await w(); ok("Back still works",await P()=="today")
    await go("learn"); await w(); await pg.reload(); await pg.wait_for_timeout(900); ok("reload keeps page",await P()=="learn"); await pg.go_back(); await w(); ok("Back after reload",await P()=="today")
    await E("window.CLS=0;new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)CLS+=e.value})).observe({type:'layout-shift'})")
    ok("hidden charts are not drawn",await E("(()=>{$('heatGrid').innerHTML='';showPage('focus');return $('heatGrid').children.length===0})()"))
    await go("me"); await pg.click("#tabStats"); await w(); ok("charts are drawn when opened",await E("$('heatGrid').children.length")>77)
    for q in ["focus","learn","me"]:
        await go(q); await pg.wait_for_timeout(800)
        r=await E("(()=>{const a=$('lens').getBoundingClientRect(),b=document.querySelector('#bnav [aria-current=page]').getBoundingClientRect(),bad=[...document.querySelectorAll('.seg')].filter(s=>{const o=s.querySelector('.chip[aria-pressed=true],.chip[aria-selected=true]'),t=s.querySelector('.seg-thumb');if(!o||!o.offsetWidth)return false;const x=o.getBoundingClientRect(),y=t.getBoundingClientRect();return Math.abs(x.left-y.left)>2||Math.abs(x.width-y.width)>2}).length;return [Math.abs(a.left-b.left),bad]})()")
        ok("highlights line up on "+q,r[0]<8 and r[1]==0,r)
    await E("document.documentElement.scrollTo(0,300)"); await go("me"); await pg.wait_for_timeout(900); ok("tap the open page to go to the top",await E("scrollY")==0)
    await go("today"); await w()
    s=await c.new_cdp_session(pg)
    async def drag(dx,dy,steps=8,hold=0):
        x,y=200,330; await s.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
        for i in range(1,steps+1): await s.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+dx*i/steps,"y":y+dy*i/steps}]}); await pg.wait_for_timeout(16+hold)
        mid=await E("parseFloat(todayCard.style.translate)||0"); await s.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]}); await pg.wait_for_timeout(700); return mid
    H=lambda: E("[hIndex,history.length]"); rest=lambda: E("!todayCard.style.translate&&!todayCard.style.opacity")
    h=await H(); m=await drag(-150,5); h2=await H(); ok("card follows the finger, then a new city",m<-60 and h2[0]==h[0]+1 and await rest(),[m,h,h2])
    await drag(150,5); ok("swipe back",(await H())[0]==h[0] and await rest())
    h=await H(); await drag(-45,2,8,40); ok("a small slow drag springs back",await H()==h and await rest())
    h=await H(); await drag(-20,-140); ok("scrolling never changes the city",await H()==h and await rest())
    await E("scrollTo(0,0)"); await go("me"); await w(); a=await pg.get_attribute("#notifyBtn","aria-checked")
    await E("window.hit=0;$('notifyBtn').onclick=()=>{hit++};0"); await pg.click("#notifyLbl"); await pg.click("#notifyBtn"); ok("the whole row works, once per tap",await E("hit")==2,await E("hit"))
    ok("nothing jumps",await E("CLS")<.02,await E("CLS")); ok("no errors",not errs,errs); await b.close(); print("FAILED",bad)
asyncio.run(main())
