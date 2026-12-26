"""v994: the app opens again with dinners planned past this week (it stopped at 'Saved data needs recovery' in v991-v993). Run: python3 tests/v994_reload_with_plans_browser.py"""
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
class Q(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
from pathlib import Path
root=str(Path(__file__).resolve().parents[1])
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Q,directory=root));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in ('index.html','meal-rotation-test.html'):
        c=b.new_context(viewport={'width':360,'height':740},service_workers='block');p=c.new_page();u=f'http://127.0.0.1:{srv.server_port}/'
        p.goto(u+'index.html');p.wait_for_timeout(800);p.evaluate('quickStartSampleWeek()');p.wait_for_timeout(800)
        p.evaluate("()=>{const l=[20,21,22].map((n,i)=>({...newRec(n,i)}));function newRec(n,i){return {id:'p'+n,date:shiftPlanDate(cookingLocalDate(new Date()),n),mealId:String(meals[i].id),shopEarly:false,applied:null}}l.push({id:'t1',date:shiftPlanDate(cookingLocalDate(new Date()),23),name:'Typed far',shopEarly:false,applied:null},{id:'t2',date:shiftPlanDate(cookingLocalDate(new Date()),6),name:'Typed near',shopEarly:false,applied:null},{id:'t3',date:shiftPlanDate(cookingLocalDate(new Date()),1),mealId:String(meals[4].id),shopEarly:false,applied:null});savePlannedMeals(activePlanId,l)}")
        pre='mealRotationTestSandboxV1:'
        p.evaluate("pre=>{for(const k of Object.keys(window.localStorage))if(k.startsWith('mealRotation'))window.localStorage.setItem(pre+k,window.localStorage.getItem(k))}",pre) if 'test' in f else None
        for turn in (1,2):
            p.goto(u+f);p.wait_for_timeout(1200);t=p.evaluate('document.body.innerText');assert 'needs recovery' not in t and p.locator('.planned-ahead-card .plan-span-name').count()>=5,(f,turn,t[-600:])
        print('PASS',f)
