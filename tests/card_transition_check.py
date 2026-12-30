"""Card transition check for Studio.html.

Opens and closes every album in Chromium. It fails when the flip clone does not
match the final card, or when a card closes without its animation.
The live DVD and ASCuarium apps start after the flip, so only those two may differ.
Usage: python3 tests/card_transition_check.py [path/to/Studio.html]
Requires: pip install playwright && playwright install chromium
"""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
f=str(Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'Studio.html').resolve())
LIVE={'aquarium','dvd'}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1280,'height':900})
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.goto('file://'+f,wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
    r=pg.evaluate('''async()=>{
      const find=(sel,root=document)=>{let e=root.querySelector(sel);if(e)return e;for(const n of root.querySelectorAll('*'))if(n.shadowRoot){e=find(sel,n.shadowRoot);if(e)return e}return null};
      const stage=find('#stage'),root=stage.getRootNode();
      find('.mode[data-mode=extended]').click(); await new Promise(r=>setTimeout(r,600));
      const E=window.CoverFlowEngine; const n=root.querySelectorAll('#stage .album').length; const out=[];
      const st=e=>{const c=getComputedStyle(e);return c.backgroundImage.slice(0,400)+'|'+c.backgroundColor+'|'+c.borderTopColor};
      const parts=['.story-head','.story-category','.story-image-view','.story-links a','h2','.story-copy','.story-tags span'];
      const snap=e=>{const o={panel:st(e)};for(const s of parts){const q=e.querySelector(s);if(q)o[s]=st(q)+'|'+getComputedStyle(q).color+'|'+getComputedStyle(q).fontFamily}return o};
      for(let i=0;i<n;i++){
        const a=E.getActive(); window.CoverFlowStory.openSelected?.();
        let g=null; for(let k=0;k<60&&!g;k++){await new Promise(r=>requestAnimationFrame(r));g=root.querySelector('.flip-back-story')}
        const ghost=g&&snap(g); await new Promise(r=>setTimeout(r,1300));
        const real=snap(root.querySelector('#storyPanel'));
        out.push({id:a.project.id,diff:ghost?Object.keys(real).filter(k=>real[k]!==ghost[k]):'noghost'});
        const had=!!root.querySelector('#storyPanel iframe'); let cg=false;
        root.querySelector('#storyClose').click(); for(let k=0;k<6;k++){await new Promise(r=>requestAnimationFrame(r));cg=cg||!!root.querySelector('.flip-ghost')}
        out.at(-1).iframe=had; out.at(-1).closeAnimated=cg; await new Promise(r=>setTimeout(r,1100));
        root.querySelector('#next').click(); await new Promise(r=>setTimeout(r,700));
      } return out}''')
    b.close()
bad=[x for x in r if not x['closeAnimated'] or (x['diff'] and x['id'] not in LIVE)]
for x in r: print('FAIL' if x in bad else 'PASS',json.dumps(x))
print('page errors:',errs[:5])
sys.exit(1 if bad or errs or len(r)!=21 else 0)
