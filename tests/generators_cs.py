# Every generated computer science question is solved again here, independently of the site's code.
from base import *
import re, math, ipaddress
def solve(t):
    I=list(map(int,re.findall(r"\d+",t)))
    if m:=re.match(r"What is binary (\d+) in",t): return int(m[1],2)
    if "written in binary" in t: return bin(I[0])[2:]
    if m:=re.match(r"What is hexadecimal (\w+)",t): return int(m[1],16)
    if "in hexadecimal?" in t: return "%X"%I[0]
    if "How many bits are in" in t: return I[0]*8
    if "largest value" in t: return 2**I[0]-1
    if t.startswith("Add in binary"): return bin(sum(int(x,2) for x in re.findall(r"[01]+",t)))[2:]
    if "What decimal value" in t: return "−%d"%(256-int(re.search(r"[01]{8}",t)[0],2))
    if "in 8-bit two's" in t: return format(-I[0]&255,"08b")
    if "XOR" in t: a,b=re.findall(r"[01]{4}",t); return format(int(a,2)^int(b,2),"04b")
    if "usable host" in t: return ipaddress.ip_network(f"10.0.0.0/{I[1]}").num_addresses-2
    if "network address" in t: return str(ipaddress.ip_network(re.search(r"[\d.]+/\d+",t)[0],strict=False).network_address)
    if "binary search need" in t: return math.floor(math.log2(I[0]))+1
    if "perfect binary" in t: return sum(2**i for i in range(I[0]+1))
    if "stack runs" in t: return I[2]
    if "queue runs" in t: return I[1]
    if "postfix" in t: return I[0]+I[1]*I[2]
    if "sum(range" in t: return sum(range(I[0]))
    if "address bits are needed" in t: return int(math.log2(I[0]*1024))
    if "Cache hit" in t: return "%g ns"%(I[0]+I[1]*I[2]/100)
    if "pipeline" in t: return I[0]+I[1]-1
    if "Jobs with" in t: w=[0,I[0],I[0]+I[1]]; return "%g"%(sum(w)/3)
    if "hash table" in t: return I[2]%I[0]
    if "selection sort" in t: return sum(range(I[0]))
    if "virtual page number" in t: return I[0]-int(math.log2(I[1]*1024))
    if "preorder" in t:
        def pre(k): return [] if not k else [k[0]]+pre([x for x in k if x<k[0]])+pre([x for x in k if x>k[0]])
        return ", ".join(map(str,pre(I)))
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(600)
    qs=await pg.evaluate("()=>{const o=[];qgList.forEach((g,i)=>{for(let t=0,k=0;t<900&&k<80;t++){const q=g();if(q&&TECH.includes(q[0])){k++;o.push([i,...q])}}});return o}")
    bad=[]
    for g,_,t,o,i,e,*st in qs:
        s=str(solve(t))
        if s!=o[i] or len(set(o))!=4 or not st or not str(st[0][-1]).endswith(o[i]): bad.append((g,t,o,o[i],s,st[0][-1] if st else None))
    print(len(qs),"questions,",len({q[0] for q in qs}),"kinds"); print("FAILED",bad[:5])
    await b.close()
asyncio.run(main())
