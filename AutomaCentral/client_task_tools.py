"""Customer Kanban validation; chronological updates are append-only."""
from datetime import date
STAGES=('A fazer','Em andamento','Aguardando revisão','Concluído','Parado')
def validate(c,get,row,old,a,now):
    old=old or {};r={**old,**row}
    r['name']=str(r.get('name') or '').strip()[:200]
    if not r['name']:raise ValueError('Informe o título da pendência')
    cid=str(r.get('client') or '');avulsa=str(r.get('clientName') or '').strip()[:200]
    if cid:
        if not get(c,'clients',cid):raise ValueError('Cliente não encontrado')
        avulsa=''
    elif not avulsa:raise ValueError('Selecione cliente ou informe nome avulso')
    r.update(client=cid,clientName=avulsa,description=str(r.get('description') or '')[:10000])
    if r.get('status') not in STAGES:raise ValueError('Etapa inválida')
    start=r.get('startDate');end=r.get('deadline')
    try:
        if not start or not end or date.fromisoformat(end)<date.fromisoformat(start):raise ValueError()
    except (ValueError,TypeError):raise ValueError('Informe datas válidas; entrega não pode anteceder início')
    if r.get('technician') and not get(c,'employees',r['technician']):raise ValueError('Técnico inválido')
    items=r.get('checklistRows',[])
    if not isinstance(items,list) or len(items)>100:raise ValueError('Checklist inválido')
    out=[]
    for x in items:
        if not isinstance(x,dict) or not str(x.get('text') or '').strip():raise ValueError('Informe descrição de cada item')
        out.append({'text':str(x['text']).strip()[:300],'done':x.get('done') is True})
    r['checklistRows']=out
    updates=list(old.get('updates') or [])
    new=str(row.get('newUpdate') or '').strip()
    if new:
        if len(updates)>=1000:raise ValueError('Limite de atualizações')
        updates.append({'text':new[:3000],'date':now(),'operator':a['login']})
    r['updates']=updates;r.pop('newUpdate',None)
    # Only defined fields are writable, keep metadata from prior version.
    return {**old,**{k:r.get(k,'') for k in ('id','name','client','clientName','description','technician','status','startDate','deadline','checklistRows','updates')}}
