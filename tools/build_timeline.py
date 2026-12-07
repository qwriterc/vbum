#!/usr/bin/env python3
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def layout(i):
 return [((660,378,620,410,-.03),(332,170,-.025),(96,626)),((442,394,585,390,.026),(826,164,.018),(710,626)),((710,382,620,410,.02),(352,178,-.016),(106,626)),((430,378,570,385,-.018),(830,172,.02),(720,626))][i%4]
def main():
 cfg=json.loads((ROOT/'config/project.json').read_text()); src=json.loads((ROOT/'content/beats.json').read_text())['beats']; vm=json.loads((ROOT/'output/voice.json').read_text()); cur=cfg['timing']['lead_in_s']; out=[]
 for i,b in enumerate(src):
  d=vm['beats'][i]['duration']; gap=.34 if b.get('move')=='scene' and i else .14; start=cur; end=start+d+gap+(cfg['timing']['takeaway_hold_s'] if i==len(src)-1 else 0); (photo,head,label)=layout(i); px,py,pw,ph,pr=photo; hx,hy,hr=head; lx,ly=label; photos=[]
  for k,aid in enumerate(b.get('assets',[])[:2]): photos.append({'id':aid,'at':round(start-.18+k*.12,4),'x':px+k*80,'y':py+k*28,'from':[px+(180 if k%2 else -220),py+90],'w':int(pw*(.82 if k else 1)),'h':int(ph*(.82 if k else 1)),'rot':pr+k*.05,'tape':[[-pw*.33,-ph*.48,-.09],[pw*.33,-ph*.48,.07]] if not k else []})
  num=bool(b.get('number')); out.append({'index':i,'id':b['beat'],'move':b.get('move','continuous'),'in':round(start,4),'out':round(end,4),'narration':b['narration'],'number':num,'photos':photos,'headline':{'text':b.get('number') or b.get('onscreen','').upper(),'x':hx,'y':hy,'rot':hr,'at':round(start+.2,4),'invert':i==0 or i==len(src)-1,'torn':[0,1,0,1]},'highlight':b.get('highlight'),'highlight_at':round(start+.65,4),'highlight_dur':.55,'sublabel':({'text':b['sublabel'],'x':lx,'y':ly,'at':round(start+.55,4)} if b.get('sublabel') else None),'arrows':[{'at':round(start+.75,4),'dur':.72,'a':[px-250,py+125],'c':[px-30,py+35],'b':[px+220,py+40]}] if photos else [],'ring':({'x':hx,'y':hy+4,'rx':150,'ry':62,'at':round(start+.48,4),'dur':.52} if num else None),'cam':{'x':(i-2)*18,'y':(i%3-1)*10,'z':1+.025*(i%4)},'sfx':b.get('sfx',[]) }); cur=end
 tl={'title':cfg['title'],'header':'ARCHIVAL COLLAGE EXPLAINER','duration':round(cur+cfg['timing']['tail_out_s'],4),'fps':cfg['output']['fps'],'beats':out}; (ROOT/'content/timeline.json').write_text(json.dumps(tl,indent=2)); print('duration',tl['duration'])
if __name__=='__main__': main()
