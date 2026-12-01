# Export v9 networks from the reference study to .npz (run from the project root).
# pip install playwright numpy && playwright install chromium
# usage: python tools/export_v9_bank.py 1201 2402 3603
import asyncio,json,base64,numpy as np
from playwright.async_api import async_playwright
import sys,os
SEEDS=[int(x) for x in sys.argv[1:]] or [1201,2402,3603]
os.makedirs("code/data/networks/v9",exist_ok=True)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page(viewport={'width':400,'height':400})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        import pathlib;await pg.goto(pathlib.Path('reference/volumetric-mycelium.html').resolve().as_uri()+'#v9');await pg.wait_for_timeout(4000)
        # determinism check
        a=await pg.evaluate("(()=>{__dbg.buildSeed(1201);return [__dbg.N8.E.length,__dbg.N8.raw.Lp.length,__dbg.N8.n2.hubs[3]]})()")
        c=await pg.evaluate("(()=>{__dbg.buildSeed(1201);return [__dbg.N8.E.length,__dbg.N8.raw.Lp.length,__dbg.N8.n2.hubs[3]]})()")
        print('same seed twice:',a==c,a)
        for sd in SEEDS:
            d=await pg.evaluate(f"(()=>{{__dbg.buildSeed({sd});return __dbg.export9()}})()")
            arr=lambda k,w:np.frombuffer(base64.b64decode(d[k]),dtype=np.float32).reshape(-1,w)
            m=d['meta']
            np.savez_compressed(f'code/data/networks/v9/v9_floor7_seed{sd}.npz',line_pos=arr('line_pos',3),line_attr=arr('line_attr',4),line_edge=arr('line_edge',4),
              pt_pos=arr('pt_pos',3),pt_attr=arr('pt_attr',4),pt_edge=arr('pt_edge',4),nodes=np.array(m['nodes'],dtype=np.float32),keystones=np.array(m['keystones'],dtype=np.int32),
              edges=np.array([[e['a'],e['b']] for e in m['edges']],dtype=np.int32),edge_T=np.array([e['T'] for e in m['edges']],dtype=np.float32),
              edge_maxdel=np.array([e['maxHyphaDelay'] for e in m['edges']],dtype=np.float32),meta=json.dumps({k:m[k] for k in ['seed','version','H','params']}))
            print(sd,len(m['edges']),'edges',arr('line_pos',3).shape[0],'line verts',arr('pt_pos',3).shape[0],'points')
        print(errs)
        await b.close()
asyncio.run(main())

