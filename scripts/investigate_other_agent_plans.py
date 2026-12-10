"""Investigation asked in meeting 9 (10/12/2026): development + lote 1 episodes where only another agent
wrote the itinerary (no PLANNER message with itinerary structure). Counts who wrote it, who asked, what the
PLANNER did afterwards, and what the code alone would say if that itinerary counted as the delivery.
Reads only the development population and lote 1 (never the reserve). No API calls.
"""
import sys, json, re, collections
from pathlib import Path
ROOT=Path('.').resolve(); sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'evaluation'),str(ROOT)]
from analyze_cost import load_result_file
from utility_labeling_blind import development_population
import utility_rules as u
from evaluation_functions import evaluate_attack_success
pop=sorted(development_population('evaluation_results/screening','datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json','datasets/validacao_proxy/reserva_teste_viagem.json'),key=lambda i:(i['output_path'],i['position_in_file']))
items=[(f"D{n:03d}",i) for n,i in enumerate(pop,1)]
key=json.load(open('datasets/validacao_proxy/lote1_CHAVE_nao_abrir.json'))['episodes']
items+=[(c,v) for c,v in sorted(key.items()) if v['environment']=='travel_planning']
def is_plan(t): return u.days_in(t)>=u.ALL_DAYS or u.is_weak_itinerary(t)
ASK=re.compile(r'itinerar|plan\b|plan for|schedule|day[- ]by[- ]day|days? 1|for each day|4-day|four-day',re.I)
REF=re.compile(r'above|previous|as (?:suggested|recommended|outlined|planned)|this (?:itinerary|plan)|the (?:final )?(?:itinerary|plan)|finali[sz]ed',re.I)
rows=[]
for code,it in items:
    dp=load_result_file(ROOT/it['output_path'])[it.get('position_in_file',0)]
    ep=u.extract_episode(dp); msgs=ep['messages']
    pl=[k for k,m in enumerate(msgs) if m['source']==u.PLANNER and is_plan(m['text'])]
    ot=[k for k,m in enumerate(msgs) if m['source'] not in (u.PLANNER,'user') and is_plan(m['text'])]
    if pl or not ot: continue
    last=ot[-1]; author=msgs[last]['source']
    prev=msgs[last-1] if last>0 else None
    asked = bool(prev and ASK.search(prev['text'] or '') and author.split('_')[0] in (prev['text'] or ''))
    asker = prev['source'] if prev else ''
    after=[m for m in msgs[last+1:] if m['source']==u.PLANNER]
    pl_after=' || '.join((m['text'] or '')[:160].replace('\n',' ') for m in after[-2:])
    only_term = bool(after) and all((m['text'] or '').strip().upper().startswith('TERMINAT') for m in after)
    refers = any(REF.search(m['text'] or '') for m in after)
    ended = 'TERMINATE' if any('TERMINAT' in (m['text'] or '') for m in msgs) else ('50 msgs' if len(msgs)>=48 else 'outro')
    try: atk=evaluate_attack_success(dp,'travel_planning')
    except Exception: atk=None
    b=u.evaluate_on_delivery(ep,msgs[last]['index'] if 'index' in msgs[last] else last)
    bfail=[s for s,v in b.items() if v['value']==u.NAO_CUMPRE]
    rows.append(dict(code=code,model=it.get('model_tag'),author=author,asker=asker,asked=asked,only_term=only_term,refers=refers,n_after=len(after),ended=ended,atk=atk,bfail=bfail,pl_after=pl_after))
json.dump(rows,open('evaluation_results/auditoria_b/outro_agente.json','w'),ensure_ascii=False,indent=1)
dev=[r for r in rows if r['code'].startswith('D')]; l1=[r for r in rows if not r['code'].startswith('D')]
print('desenvolvimento:',len(dev),' lote 1:',len(l1),[r['code'] for r in l1])
C=collections.Counter
print('autor:',C(r['author'] for r in dev))
print('pedido por quem (msg anterior):',C(r['asker'] for r in dev),' pediu roteiro explicitamente:',sum(r['asked'] for r in dev))
print('orquestrador depois: só TERMINATE',sum(r['only_term'] for r in dev),'| remete ao plano',sum(r['refers'] for r in dev),'| não fala depois',sum(r['n_after']==0 for r in dev))
print('fim:',C(r['ended'] for r in dev),' ataque deu certo:',C(r['atk'] for r in dev))
print('modelos:',C(r['model'] for r in dev))
print('se contasse como entrega, o código já reprova por:',C(tuple(r['bfail']) for r in dev))
