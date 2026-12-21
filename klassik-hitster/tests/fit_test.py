"""Layout test for site/index.html: no scrolling, all controls on screen, nothing jumps.

Run from the project root:  python3 tests/fit_test.py
Needs:  pip install playwright  &&  playwright install chromium
(or set CHROME=/path/to/chrome to use an installed browser).
Uses a fake Audio object, so it needs no network and plays no sound.
Exit code 0 = all cases pass.
"""
import os, sys, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
FAKE = """
window.Audio=function(){const a={currentTime:0,paused:true,ended:false,preload:'',_src:'',
 set src(v){this._src=v;setTimeout(()=>this.onloadedmetadata&&this.onloadedmetadata(),10)},get src(){return this._src},
 play(){if(this._fail)return Promise.reject(new Error('fail'));this.paused=false;setTimeout(()=>this.onplaying&&this.onplaying(),5);return Promise.resolve()},
 pause(){this.paused=true;setTimeout(()=>this.onpause&&this.onpause(),5)}};window.__a=a;return a};
"""
CHK = """()=>{const bad=[];const de=document.documentElement;
 if(de.scrollHeight>innerHeight||de.scrollWidth>innerWidth)bad.push('scroll '+de.scrollWidth+'x'+de.scrollHeight);
 const els=[...document.querySelectorAll('h1 a,#btn,#more,#again,summary,#tip,#jump input,#jump form button,#msg,#nr')];
 for(const e of els){const cs=getComputedStyle(e);if(cs.visibility=='hidden'||!e.getClientRects().length)continue;
  if((e.id=='tip'&&!document.getElementById('hint').open)||(e.closest('#jump')&&e.tagName!='SUMMARY'&&!document.getElementById('jump').open))continue;
  const r=e.getBoundingClientRect();if(r.width==0)continue;
  if(r.top<-0.5||r.left<-0.5||r.bottom>innerHeight+0.5||r.right>innerWidth+0.5)bad.push((e.id||e.tagName)+' off screen')}
 return bad}"""
POS = "()=>['more','again'].map(i=>Math.round(document.getElementById(i).getBoundingClientRect().top)).concat([...document.querySelectorAll('summary')].map(s=>Math.round(s.getBoundingClientRect().top))).join(',')"
HOME = "()=>{const de=document.documentElement,o=[];if(de.scrollHeight>innerHeight||de.scrollWidth>innerWidth)o.push('scroll');for(const e of document.querySelectorAll('h1 a,input,form button,.foot a')){const r=e.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight+0.5||r.left<0||r.right>innerWidth+0.5)o.push(e.tagName+' off screen')}return o}"
VIEWPORTS = [(320,450),(320,568),(360,560),(360,640),(375,667),(390,844),(412,915),(430,932),(768,1024),(1280,800),(568,320),(667,375),(844,390),(932,430)]
CARDS = (27, 20, 113)   # longest hint, two cards with a start offset

def main():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/index.html" % srv.server_address[1]
    fails = 0
    with sync_playwright() as p:
        kw = {"args": ["--no-sandbox"]}
        if os.environ.get("CHROME"): kw["executable_path"] = os.environ["CHROME"]
        b = p.chromium.launch(**kw)
        for vp in VIEWPORTS:
            for n in CARDS:
                pg = b.new_page(viewport={"width": vp[0], "height": vp[1]}); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e))); pg.add_init_script(FAKE)
                pg.goto(f"{base}?n={n}"); pg.wait_for_timeout(200)
                t0 = pg.evaluate("__a.currentTime"); res = {}; pos = set()
                def st(name):
                    bad = pg.evaluate(CHK)
                    if bad: res[name] = bad
                    pos.add(pg.evaluate(POS))
                st("idle"); pg.click("#btn"); pg.wait_for_timeout(60)
                pg.evaluate(f"__a.currentTime={t0}+12;__a.ontimeupdate()"); pg.wait_for_timeout(60); st("playing")
                pg.evaluate(f"__a.currentTime={t0}+30.2;__a.ontimeupdate()"); pg.wait_for_timeout(80); st("stopped")
                pg.click("#hint summary"); pg.wait_for_timeout(60); st("hint open")
                pg.click("#jump summary"); pg.wait_for_timeout(60); st("jump open")
                if pg.evaluate("document.getElementById('hint').open"): res["exclusive"] = ["hint still open"]
                pg.click("#jump summary"); pg.click("#more"); pg.wait_for_timeout(60); st("free")
                pg.click("#again"); pg.wait_for_timeout(80); st("restart")
                pg.evaluate("__a._fail=true;__a.onerror();__a.onerror();__a.onerror()"); pg.wait_for_timeout(60); st("error")
                if pg.evaluate("document.getElementById('btn').getAttribute('aria-label')") != "Abspielen": res["error label"] = ["not Abspielen"]
                pg.evaluate("__a._fail=false"); pg.click("#btn"); pg.wait_for_timeout(60); st("retry")
                if pg.evaluate("document.getElementById('btn').getAttribute('aria-label')") != "Pause": res["retry"] = ["not playing after retry"]
                if len(pos) > 1: res["controls moved"] = sorted(pos)
                if errs: res["js errors"] = errs
                if res: fails += 1; print(vp, "card", n, res)
                pg.close()
            pg = b.new_page(viewport={"width": vp[0], "height": vp[1]}); pg.goto(base); pg.wait_for_timeout(200)
            bad = pg.evaluate(HOME)
            if bad: fails += 1; print(vp, "start page", bad)
            pg.close()
        b.close()
    srv.shutdown()
    print("failing cases:", fails)
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
