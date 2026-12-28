from base import *
async def main():
  async with async_playwright() as p:
    b,c=await ctx(p); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); E=pg.evaluate
    await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(700)
    # the "alerts are blocked" explanation can appear at any moment after adding a reminder
    async def go(q): # half way down a page the menu is folded into a button
        if await pg.is_visible("#navPill"): await pg.click("#navPill")
        await pg.click(f"#bnav [data-page={q}]")
    await pg.add_locator_handler(pg.locator("#alertBox .box"),lambda: pg.click("#alertClose"))
    print("back hidden",not await pg.is_visible("#modeDaily")); d=await pg.text_content("#city")
    await pg.click("#btn"); print("back shown",await pg.is_visible("#modeDaily")); await pg.click("#modeDaily"); print("back works",await pg.text_content("#city")==d and not await pg.is_visible("#modeDaily"))
    await pg.click("#cityMore summary"); await pg.select_option("#cityPick",label="Taipei"); print("pin",await pg.text_content("#city"),"|",await pg.text_content("#cityMoreT"))
    await pg.click("#favBtn"); await pg.click("#newsBtn"); await pg.click("#wClose")
    await go('focus'); await pg.click("#soundBox > summary"); await pg.click("#sndPick [data-snd=waves]"); print("sound",await E("noiseOn")); await pg.click("#ownMus > summary"); await pg.fill("#musUrl","https://open.spotify.com/playlist/37i9dQZF1DX8NTLI2TtZa6"); await pg.click("#musSave"); await pg.wait_for_timeout(300); print("music opts",await pg.is_visible("#optAuto"))
    await pg.click("#tStart"); print("reset shown",await pg.is_visible("#tReset")); await pg.click("#tReset"); await pg.click("#zenBtn"); await pg.click("#zExit")
    await pg.reload(); await pg.wait_for_timeout(500); print("fold kept",await E("$('soundBox').open"))
    await go('me'); await pg.click("#favToggle"); await pg.click("#favClose"); await pg.click("#setBtn"); print("thumbs",await E("[...document.querySelectorAll('#sGrid .seg-thumb')].every(t=>t.offsetWidth>20)")); await pg.screenshot(path="set.png")
    await pg.select_option("#langSel","zh"); await pg.click("#sClose"); await pg.click("#tabRemind"); await pg.click("#rAdd"); await pg.wait_for_timeout(300); await pg.screenshot(path="rem.png")
    small=[]
    for q in ["today","focus","learn","me"]:
        await go(q); small+=await E("[...document.querySelectorAll('button,select,summary,a')].filter(e=>e.offsetParent&&!e.closest('#heatGrid')&&e.getBoundingClientRect().height<36).map(e=>(e.id||e.className)+Math.round(e.getBoundingClientRect().height))")
    print("small",small,"errs",errs); await b.close()
asyncio.run(main())
