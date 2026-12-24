import asyncio, sys, json, glob
from playwright.async_api import async_playwright
SW=lambda w:None
async def ctx(p, w=390,h=844, lang="en-US", touch=True, live=False, motion="no-preference"):
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"]+(["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"] if live else []))
    c=await b.new_context(viewport={"width":w,"height":h},device_scale_factor=2 if w<600 else 1,locale=lang,has_touch=touch,is_mobile=w<600,timezone_id="Asia/Taipei",reduced_motion=motion)
    # the live 3D city has its own test; elsewhere the still picture keeps runs quick
    if not live: await c.add_init_script("if(location.protocol==='http:'&&!localStorage.getItem('sdb.prefs'))localStorage.setItem('sdb.prefs','{\"live\":\"off\"}')")
    # keep outside hosts out of the test
    async def r(route):
        u=route.request.url
        if u.startswith("http://localhost"): await route.continue_()
        elif "open-meteo" in u: await route.fulfill(json={"current":{"temperature_2m":21.3,"weather_code":2,"is_day":1}})
        else: await route.abort()
    await c.route("**/*",r)
    return b,c
