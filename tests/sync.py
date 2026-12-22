from base import *
AUTH="""export const getAuth=()=>({});export class GoogleAuthProvider{setCustomParameters(){}};export const browserLocalPersistence=1;
const n=async()=>{};export const setPersistence=n,signInWithPopup=n,signInWithRedirect=n,signOut=n,signInWithEmailAndPassword=n,createUserWithEmailAndPassword=n,sendPasswordResetEmail=n,sendEmailVerification=n,updateProfile=n,deleteUser=n,getRedirectResult=async()=>null;
export const onAuthStateChanged=(a,f)=>setTimeout(()=>f({uid:'u1',email:'t@example.com',displayName:'Test',providerData:[]}),600);"""
FS="""const g=()=>JSON.parse(sessionStorage.cloud||'null');export const initializeFirestore=()=>({}),persistentLocalCache=()=>1,doc=(d,...p)=>p.join('/'),collection=doc,query=x=>x,orderBy=()=>1,limit=()=>1,serverTimestamp=()=>1;
export const getDoc=async()=>({exists:()=>!!g(),data:g});export const setDoc=async(r,v)=>{if(window.FAIL||sessionStorage.fail)throw {code:'unavailable'};if(r.startsWith('users'))sessionStorage.cloud=JSON.stringify(v)};export const onSnapshot=()=>()=>{};export const getDocs=async()=>({docs:[]});export const deleteDoc=async()=>{};"""
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); 
    await c.route("**/firebasejs/**",lambda r:r.fulfill(content_type="text/javascript",headers={"access-control-allow-origin":"*"},body="export const initializeApp=()=>({})" if "app.js" in r.request.url else AUTH if "auth" in r.request.url else FS))
    pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(2500)
    cl=lambda:pg.evaluate("[JSON.parse(sessionStorage.cloud).shared.favs, favs, localStorage['sdb.dirty']||null]")
    print("first",await cl(), await pg.text_content("#syncBtn"))
    # offline edit, then reload while cloud holds older data + another device's favourite
    await pg.evaluate("sessionStorage.fail='1';favs.push('b7');store.set('sdb.favs',favs)"); await pg.wait_for_timeout(1300); print("offline",await cl())
    await pg.evaluate("(()=>{const c=JSON.parse(sessionStorage.cloud);c.shared.favs=['b3'];sessionStorage.cloud=JSON.stringify(c);delete sessionStorage.fail})()")
    await pg.reload(); await pg.wait_for_timeout(2000); r=await cl(); print("merged",r); assert set(r[1])=={"b3","b7"}==set(r[0]) and r[2] is None
    # clean start: a removal made on another device must stick
    await pg.evaluate("(()=>{const c=JSON.parse(sessionStorage.cloud);c.shared.favs=['b3'];sessionStorage.cloud=JSON.stringify(c)})()")
    await pg.reload(); await pg.wait_for_timeout(2000); r=await cl(); print("clean",r); assert r[1]==["b3"]; print(errs)
    await b.close()
asyncio.run(main())
