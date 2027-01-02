from base import *
# nothing may stick out of its card, run off the screen or get cut, on any page or dialog, in every language and width
SCAN="""()=>{const o=[],W=innerWidth,vis=e=>{const r=e.getBoundingClientRect();return r.width>2&&r.height>2&&getComputedStyle(e).visibility!=='hidden'};
 const top=[...document.querySelectorAll('.modal:not([hidden])')].at(-1)?.querySelector('.box')||document.querySelector('.wrap');
 const scrolls=e=>{for(let p=e.parentElement;p&&p!==top;p=p.parentElement)if(/auto|scroll|hidden/.test(getComputedStyle(p).overflowX))return true;return false};
 top.querySelectorAll('button,input,select,summary,h1,h2,h3,p,a,li,label,canvas,.chip').forEach(e=>{if(!vis(e)||e.closest('.sr,[hidden]')||scrolls(e))return;const r=e.getBoundingClientRect(),n=(e.id||e.className||e.tagName)+':'+(e.textContent||e.placeholder||'').trim().slice(0,18);
  if(r.right>W+1||r.left<-1)o.push('screen '+n+' '+Math.round(r.left)+'-'+Math.round(r.right));
  const c=e.closest('.card,.panel,.modal .box');if(c&&c!==e){const q=c.getBoundingClientRect(),s=getComputedStyle(c),L=q.left+parseFloat(s.paddingLeft)-9,R=q.right-parseFloat(s.paddingRight)+9;if((r.right>R||r.left<L-4)&&!e.closest('.rlist,#subjs'))o.push('card '+n+' '+Math.round(r.right-R+9))}
  if(e.tagName==='BUTTON'&&e.children.length===0&&e.textContent.trim().length<=3&&r.height>62)o.push('squeezed '+n);
  if((e.tagName==='BUTTON'||e.tagName==='SUMMARY')&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX!=='visible'&&getComputedStyle(e).textOverflow!=='ellipsis')o.push('cut '+n)});
 const B=[...top.querySelectorAll('button,input,select')].filter(e=>vis(e)&&!e.closest('[hidden]')&&!scrolls(e)).map(e=>[e,e.getBoundingClientRect()]);
 for(let i=0;i<B.length;i++)for(let j=i+1;j<B.length;j++){const[a,x]=B[i],[b,y]=B[j];if(a.parentElement===b.parentElement&&a.parentElement.id==='subjs'||a.contains(b)||b.contains(a)||/fixed|sticky|absolute/.test(getComputedStyle(a).position+getComputedStyle(b).position))continue;const w=Math.min(x.right,y.right)-Math.max(x.left,y.left),h=Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top);if(w>3&&h>-1)o.push('touching '+(a.id||a.className)+' '+(a.textContent||'').trim().slice(0,12)+' + '+(b.id||b.className)+' '+(b.textContent||'').trim().slice(0,12))}
 return [...new Set(o)]}"""
PANES={"today":"showPage('today')","more":"document.querySelectorAll('.todaycard details').forEach(d=>d.open=true)","focus":"showPage('focus');document.querySelectorAll('.panel details').forEach(d=>d.open=true)","words":"showPage('learn');setLearn('words')","pick":"setSubs([]);setLearn('quiz');drawLearn();document.querySelectorAll('#qGroups details').forEach(d=>d.open=true)","quiz":"setSubs(['calc','hist','geo']);nextQuestion();learn.picked=0;drawLearn()","exam":"startExam(20)","result":"exam.qs.forEach(x=>x.a=0);submitExam()",
 "goals":"exam=null;saveExam();showPage('me');$('tabGoals').click()","stats":"$('tabStats').click()","remind":"$('tabRemind').click()",
 "settings":"showPage('me');$('setBtn').click()","favs":"$('settings').hidden=true;$('favToggle').click()","review":"$('favs').hidden=true;$('reviewBtn').click()","tutor":"$('review').hidden=true;openTutor()","world":"$('tutor').hidden=true;$('newsBtn').click()",
 **{"edit-"+k:"$('world').hidden=true;openEditor('%s')"%k for k in ["cities","companies","quiz","words","quotes"]},"shut":"$('editor').hidden=true"}
async def main():
  bad={}
  async with async_playwright() as p:
    for w,h in [(320,568),(360,740),(390,844),(844,390),(568,320),(768,1024),(1280,800)]:
      b,c=await ctx(p,w,h); pg=await c.new_page(); E=pg.evaluate; await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_function("bankReady"); await E('0')
      for l in ["zh","en","es","ja"]:
        await E("l=>toggleLang(l)",l); await pg.wait_for_timeout(150)
        for n,js in PANES.items():
          await E(js+";0"); await pg.wait_for_timeout(430 if n in("today","focus","words","goals","settings","favs","review","tutor","world") else 60)
          if n in ("settings","favs","review","tutor","world") or n.startswith("edit-"):
            if not await E("document.querySelectorAll('.modal:not([hidden])').length===1"): bad.setdefault("not open "+n,[]).append((w,l))
          elif h<520 and await E("(()=>{const a=$('bnav').getBoundingClientRect();return [...document.querySelectorAll('.card,.panel')].some(e=>{const b=e.getBoundingClientRect();return b.width&&b.left<a.right})})()"): bad.setdefault("menu over the page "+n,[]).append((w,l))
          for x in await E(SCAN): bad.setdefault(n+" "+x.split(":")[0].split(" + ")[0],[]).append((w,l,x))
      await b.close()
  for k,v in bad.items(): print("FAIL",k,len(v),v[:3])
  print("FAILED",list(bad))
if __name__=="__main__": asyncio.run(main())
