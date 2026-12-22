import asyncio, sys, json, glob
from playwright.async_api import async_playwright
SW=lambda w:None
async def ctx(p, w=390,h=844, lang="en-US", touch=True):
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    c=await b.new_context(viewport={"width":w,"height":h},device_scale_factor=2 if w<600 else 1,locale=lang,has_touch=touch,is_mobile=w<600,timezone_id="Asia/Taipei")
    # keep outside hosts out of the test
    async def r(route):
        u=route.request.url
        if u.startswith("http://localhost"): await route.continue_()
        elif "open-meteo" in u: await route.fulfill(json={"current":{"temperature_2m":21.3,"weather_code":2,"is_day":1}})
        else: await route.abort()
    await c.route("**/*",r)
    return b,c
