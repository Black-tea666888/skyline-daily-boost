# Every generated calculus question is solved again with sympy and compared.
from base import *
from sympy import *
import re
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication
X,Y=symbols("x y")
SUP=str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹","0123456789")
def P(t):
    t=re.sub("[⁰¹²³⁴⁵⁶⁷⁸⁹]+",lambda m:"**"+m[0].translate(SUP),t).replace("·","*").replace("−","-").replace("^","**").replace("∞","oo").replace("ln x","log(x)").replace("ln(","log(")
    t=re.sub(r"\be\*\*","E**",t); t=re.sub(r"(\d)e\*\*",r"\1*E**",t); t=re.sub(r"(\d) (sin|cos|log)",r"\1*\2",t); t=re.sub(r"(\))(?=\()",r"\1*",t); t=re.sub(r"(\d)\(",r"\1*(",t)
    return parse_expr(t,transformations=standard_transformations+(implicit_multiplication,),local_dict={"x":X,"y":Y})
def same(a,b): return simplify(a-b)==0
def check(t,ans):
    a=ans.replace(" + C","")
    if t.startswith("d/dx"): return same(diff(P(t[5:-4]),X),P(a))
    if m:=re.match(r"∫ from 0 to (\d+) of (.*) dx = \?",t): return same(integrate(P(m[2]),(X,0,int(m[1]))),P(a))
    if m:=re.match(r"∫ (.*) dx = \?",t): return "+ C" in ans and same(diff(P(a),X),P(m[1]))
    if m:=re.match(r"lim\(x→(.+?)\) (.*) = \?",t): return same(limit(P(m[2]),X,P(m[1])),P(a))
    if m:=re.match(r"At which x does f\(x\) = (.*) have its relative (\w+)\?",t):
        f=P(m[1]); v=P(a); return diff(f,X).subs(X,v)==0 and (diff(f,X,2).subs(X,v)<0)==(m[2]=="maximum")
    if m:=re.match(r"If f\(x, y\) = (.*), what is ∂f/∂x at \(1, (\d+)\)\?",t): return diff(P(m[1].replace("y","*y")),X).subs({X:1,Y:int(m[2])})==P(a)
    raise ValueError(t)
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(600)
    qs=await pg.evaluate("()=>{const o=[];qgList.forEach((g,i)=>{const s=new Set();for(let t=0;t<400&&s.size<12;t++){const q=g();if(q&&q[0]==='calc'&&!s.has(q[1])){s.add(q[1]);o.push([i,...q])}}});return o}")
    bad=[]
    for g,_,t,o,i,e,*st in qs:
        good=check(t,o[i]); wrong=[]
        for k,x in enumerate(o):
            if k!=i:
                try:
                    if check(t,x): wrong.append(x)
                except Exception: pass
        if not good or wrong or len(set(o))!=4 or not st or not st[0] or o[i].replace(" + C","").replace("·","") not in st[0][-1].replace("·",""): bad.append((g,t,o[i],wrong,st[0][-1] if st else None))
    print(len(qs),"generated questions,",len({q[0] for q in qs}),"kinds"); print("FAILED",bad[:6])
    await b.close()
asyncio.run(main())
