"""v851: imported recipes whose only link is a Trello card (or a search page) are not fetched in the background; recipes with a
website link get their steps. Before, the queue retried Trello cards every 5 minutes and the website recipes waited behind them.
Run: python3 tests/v851_trello_steps_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h851={
 urls:()=>[recipeFetchableUrl('https://trello.com/c/abc'),recipeFetchableUrl('https://www.google.com/search?q=pie'),recipeFetchableUrl('https://www.budgetbytes.com/x/'),recipeFetchableUrl('ftp://x.com/y')],
 run:async()=>{const asked=[];const real=window.fetch;window.fetch=async(u)=>{asked.push(String(u));if(/trello\.com/.test(String(u)))throw TypeError('blocked');return new Response('<html><head><script type="application/ld+json">{"@type":"Recipe","name":"Web soup","recipeIngredient":["1 cup rice"],"recipeInstructions":[{"@type":"HowToStep","text":"Cook the rice."}]}<\/script></head></html>',{status:200,headers:{'content-type':'text/html'}})};
  const base={ingredients:['1 cup rice'],instructions:[],notes:'',labels:[],cat:meals[0].cat,recipeImportPending:true};
  const a={...base,id:90001,name:'Trello only',url:'https://trello.com/c/aaaa',originalRecipeUrl:'https://trello.com/c/aaaa',importSourceId:'trello:a'},w={...base,id:90002,name:'Web soup',url:'https://trello.com/c/bbbb',originalRecipeUrl:'https://www.budgetbytes.com/web-soup/',sourceUrl:'https://www.budgetbytes.com/web-soup/',importSourceId:'trello:b'};
  meals.push(a,w);persist();
  try{await enrichImportedRecipes([90001,90002]);for(let i=0;i<40&&(meals.find(m=>m.id===90002).recipeImportPending);i++)await new Promise(r=>setTimeout(r,100))}finally{window.fetch=real}
  const A=meals.find(m=>m.id===90001),W=meals.find(m=>m.id===90002);
  return {trelloAsked:asked.filter(u=>/trello/.test(u)).length,aPending:!!A.recipeImportPending,wSteps:(W.instructions||[]).filter(x=>x.type==='step').map(x=>x.text),wPending:!!W.recipeImportPending}},
 board:()=>recipeImportTrelloBoard({lists:[{id:'l',name:'Dinners'}],labels:[],checklists:[{idCard:'c1',name:'Ingredients',checkItems:[{name:'1 lb beef',pos:1}]},{idCard:'c2',name:'Ingredients',checkItems:[{name:'1 cup rice',pos:1}]}],cards:[{id:'c1',name:'Chili',idList:'l',desc:'',shortUrl:'https://trello.com/c/c1'},{id:'c2',name:'Rice',idList:'l',desc:'https://www.budgetbytes.com/rice/',shortUrl:'https://trello.com/c/c2'}]}).map(r=>recipeImportMealBase(r,r.importSourceId,new Map(),true).recipeImportPending)
};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name)
    assert p.evaluate('h851.urls()')==[False,False,True,False], p.evaluate('h851.urls()')
    assert p.evaluate('h851.board()')==[False,True], ('only the card with a website waits for steps', p.evaluate('h851.board()'))
    r=p.evaluate('h851.run()'); print(name,r)
    assert r['trelloAsked']==0 and r['aPending'] is False, r
    assert r['wSteps']==['Cook the rice.'] and r['wPending'] is False, r
    assert not errors,errors; print('PASS',name,'v851 Trello cards are not fetched'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
