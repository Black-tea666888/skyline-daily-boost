# Generated questions for the general subjects, solved again independently.
from base import *
import re, math, statistics as S
from fractions import Fraction as F
def solve(t):
    n=t.replace(",","") if "simple interest" in t or "compounded" in t else t
    I=list(map(int,re.findall(r"\d+",n)))
    fr=lambda x:str(x)
    if "% of " in t: return fr(F(I[0]*I[1],100))
    if m:=re.match(r"What is (\d+)/(\d+) \+ (\d+)/(\d+)",t): a,b,c,d=map(int,m.groups()); return fr(F(a,b)+F(c,d))
    if m:=re.match(r"What is (\d+ \+ \d+ × \d+ − \d+)\?",t): return str(eval(m[1].replace("×","*").replace("−","-")))
    if "average speed" in t: return f"{F(I[0],I[1])} km/h"
    if "greatest common" in t: return str(math.gcd(*I))
    if t.startswith("Solve"): return f"x = {F(I[2]-I[1],I[0])}"
    if t.startswith("If x + y"): return fr(F(I[0]+I[1],2))
    if "roots of" in t:
        b,c=I[-3],I[-2]; r=[x for x in range(1,300) if x*x-b*x+c==0]; return " and ".join(map(str,r))
    if t.startswith("Expand"): return f"x² + {I[0]+I[1]}x + {I[0]*I[1]}"
    if "slope of the line through" in t: return fr(F(I[3]-I[1],I[2]-I[0]))
    if "of the sequence" in t: return str(range(I[1],10**6,I[2]-I[1])[I[0]-1])
    if "the mean of" in t: return fr(F(sum(I),len(I)))
    if "the median of" in t: return str(S.median(I))
    if "drawing red" in t: return fr(F(I[0],I[0]+I[1]))
    if "choose 2 people" in t: return str(math.comb(I[1],2))
    if "simple interest" in t: return f"{I[0]*I[1]*I[2]//100:,}"
    if "compounded" in t: return f"{int(F(I[0])*F(100+I[1],100)**2):,}"
    if "% off" in t: return fr(F(I[0]*(100-I[1]),100))
    if "percent increase" in t: return f"{F(100*(I[1]-I[0]),I[0])}%"
    if "net force" in t: return f"{I[0]*I[1]} N"
    if "resistor" in t: return f"{I[0]*I[1]} V"
    if "density" in t: return f"{F(I[0],I[1])} g/cm³"
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(600)
    qs=await pg.evaluate("()=>{const o=[],K=['arith','alg','stat','money','phys','chem','geo'];qgList.forEach((g,i)=>{for(let t=0,k=0;t<900&&k<80;t++){const q=g();if(q&&K.includes(q[0])){k++;o.push([i,...q])}}});return o}")
    data=await pg.evaluate("[Object.fromEntries(CAPITALS),Object.fromEntries(ELEMENTS)]"); bad=[]
    for g,sub,t,o,i,e,*st in qs:
        a=o[i]
        if "capital of" in t or "chemical symbol" in t or "has the symbol" in t:
            right=any(k.lower() in (t+a).lower() and v in t+a and {k.lower(),v.lower()}&{a.lower()} for d in data for k,v in d.items()); s=a if right else "?"
        else:
            s=solve(t)
            if not st or not str(st[0][-1]).endswith(a): bad.append(("steps",t,a,st))
        if s!=a or len(set(o))!=4: bad.append((g,t,o,a,s))
    dup=await pg.evaluate("new Set(CAPITALS.map(c=>c[1])).size===CAPITALS.length&&new Set(ELEMENTS.map(c=>c[1])).size===ELEMENTS.length")
    print(len(qs),"questions,",len({q[0] for q in qs}),"kinds, pairs unique:",dup); print("FAILED",bad[:5])
    await b.close()
asyncio.run(main())
