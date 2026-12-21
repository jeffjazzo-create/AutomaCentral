"""Apuração gerencial: originais preservados, ajustes separados e auditados."""
from datetime import date,timedelta,datetime
from point_tools import mins,schedule_for as legacy_schedule
import access_local as access

SLOTS=('Entrada','Intervalo','Retorno','Saída')
DAYS=('Seg','Ter','Qua','Qui','Sex','Sáb','Dom')
def integer(v,default=0,lo=0,hi=1440):
    try:n=int(v)
    except (ValueError,TypeError):n=default
    if not lo<=n<=hi:raise ValueError('Valor fora do intervalo permitido')
    return n
def times(v):
    if not isinstance(v,list) or len(v)!=4:raise ValueError('Informe quatro campos de horário')
    result=[]
    for x in v:
        if x in ('',None):result.append('');continue
        if not isinstance(x,str) or len(x)!=5 or mins(x) is None:raise ValueError('Hora inválida (HH:mm)')
        result.append(x)
    return result
def intervals(v):
    if not any(v):return [],False
    if not v[0] or not v[3] or bool(v[1])!=bool(v[2]):return [],True
    t=[];last=-1
    for x in v:
        if not x:continue
        m=mins(x)
        if m is None:return [],True
        while m<last:m+=1440
        t.append(m);last=m
    if t[-1]-t[0]>1440 or any(t[i]>=t[i+1] for i in range(0,len(t),2)):return [],True
    return list(zip(t[::2],t[1::2])),False
def length(p):return sum(b-a for a,b in p)
def normalize_schedule(row):
    name=str(row.get('name','')).strip()[:120]
    if not name:raise ValueError('Informe o nome da jornada')
    days=row.get('days')
    if not isinstance(days,list) or len(days)!=7:raise ValueError('Informe os sete dias da semana')
    out=[]
    for d in days:
        v=times(d.get('times',[]));p,bad=intervals(v)
        if bad:raise ValueError('A jornada deve ter entrada e saída, e intervalo completo quando informado')
        out.append({'times':v,'freeLunch':bool(d.get('freeLunch')),'neutral':bool(d.get('neutral')),'compensated':bool(d.get('compensated'))})
    cfg=row.get('rules') or {}
    rules={'bank':bool(cfg.get('bank',True)),'toleranceMark':integer(cfg.get('toleranceMark'),0,0,60),'toleranceDay':integer(cfg.get('toleranceDay'),0,0,120),'lunchToleranceZero':bool(cfg.get('lunchToleranceZero',True)),
        'extraBefore':bool(cfg.get('extraBefore',True)),'extraAfter':bool(cfg.get('extraAfter',True)),'extraLunch':bool(cfg.get('extraLunch',True)),'weeklyLimit':integer(cfg.get('weeklyLimit'),2640,0,10080),
        'nightStart':str(cfg.get('nightStart') or '22:00'),'nightEnd':str(cfg.get('nightEnd') or '05:00'),'rates':{}}
    if mins(rules['nightStart']) is None or mins(rules['nightEnd']) is None:raise ValueError('Faixa noturna inválida')
    for k in ('work','sat','sun','holiday'):
        rate=(cfg.get('rates') or {}).get(k,[50,50] if k=='work' else [100,100] if k in ('sun','holiday') else [50,50])
        if not isinstance(rate,list) or len(rate)!=2:raise ValueError('Percentuais inválidos')
        rules['rates'][k]=[integer(x,50,0,500) for x in rate]
    return {'name':name,'days':out,'rules':rules,'status':'Inativo' if row.get('status')=='Inativo' else 'Ativo','notes':str(row.get('notes',''))[:1000]}
def legacy_day(s):
    if not s:return {'times':['']*4,'freeLunch':False,'neutral':True,'compensated':False}
    v=[(str(s.get(k) or '')[:5] if mins(s.get(k)) is not None else '') for k in ('start','breakStart','breakEnd','end')]
    if not (v[1] and v[2]):v[1]=v[2]=''
    return {'times':v,'freeLunch':False,'neutral':True,'compensated':False}
def get_day(d,e,schedules,scales):
    # Dated assignments have priority; inactive schedules remain usable for historical assignments.
    active=sorted([x for x in scales if x.get('technician')==e['id'] and x.get('status','Ativa')=='Ativa' and (not x.get('startDate') or x['startDate']<=d.isoformat()) and (not x.get('endDate') or d.isoformat()<=x['endDate'])],key=lambda x:x.get('startDate',''),reverse=True)
    sc=active[0] if active else None
    sched=schedules.get((sc or {}).get('schedule') or e.get('schedule'))
    if sched and sched.get('days'):
        if sc and sc.get('cycle')=='Cíclica':
            try:
                n=int(sc['workDays']);off=int(sc['offDays']);delta=(d-date.fromisoformat(sc['startDate'])).days
                if delta<0 or delta%(n+off)>=n:return sched,legacy_day(None)
            except (ValueError,KeyError,TypeError,ZeroDivisionError):return sched,legacy_day(None)
        return sched,sched['days'][d.weekday()]
    x=legacy_schedule(d,e,schedules,scales)
    return sched,legacy_day(x)
def night_count(a,b,start,end):
    total=0
    if start==end:return 0
    for day in range(-1,3):
        x=day*1440+start;y=day*1440+end+(1440 if end<start else 0)
        total+=max(0,min(b,y)-max(a,x))
    return total
def correction(row):
    status=row.get('status','Normal')
    if status not in ('Normal','Falta','Folga','Feriado','Abono'):raise ValueError('Situação inválida')
    reason=str(row.get('reason','')).strip()[:500]
    if not reason:raise ValueError('Justificativa obrigatória')
    override=bool(row.get('override'))
    v=times(row.get('times',['']*4)) if override else []
    if override and intervals(v)[1]:raise ValueError('Corrija pares incompletos antes de salvar')
    return {'status':status,'reason':reason,'override':override,'times':v,'bank':integer(row.get('bank'),0,-1440,1440),'abono':integer(row.get('abono'),0,0,1440)}
def grid(start,end,employees,schedules,scales,punches,justifications,adjustments,corrections,now=None):
    first,last=date.fromisoformat(start),date.fromisoformat(end)
    if last<first or (last-first).days>366:raise ValueError('Período de até 367 dias')
    today=(now or datetime.now(access.SAO_PAULO)).date()
    sched={x['id']:x for x in schedules};out=[]
    for e in employees:
        eid=e['id'];byday={};open_day=None
        for p in sorted((x for x in punches if x.get('technician')==eid and x.get('type') in SLOTS and (first-timedelta(days=1)).isoformat()<=str(x.get('date',''))<=(last+timedelta(days=1)).isoformat()),key=lambda x:(x.get('date',''),x.get('time',''),x.get('recordedAt',''))):
            ds=p['date'];kind=p['type']
            if kind=='Entrada':open_day=ds
            bucket=open_day if open_day and kind!='Entrada' and (date.fromisoformat(ds)-date.fromisoformat(open_day)).days<=1 else ds
            byday.setdefault(bucket,[]).append(p)
            if kind=='Saída':open_day=None
        running=0
        for delta in range((last-first).days+1):
            d=first+timedelta(days=delta);ds=d.isoformat();s,day=get_day(d,e,sched,scales);rules=(s or {}).get('rules') or {}
            plan,badplan=intervals(day['times']);planned=length(plan)
            if s and not s.get('days') and plan and not day['times'][1]:planned=max(0,planned-integer(s.get('breakMinutes'),0))
            marks=byday.get(ds,[]);original=['']*4;duplicates=False
            for p in marks:
                i=SLOTS.index(p['type'])
                if original[i]:duplicates=True
                else:original[i]=str(p.get('time',''))[:5]
            hist=[x for x in corrections if x.get('technician')==eid and x.get('date')==ds]
            hist.sort(key=lambda x:x.get('updated',''));c=hist[-1] if hist else {}
            v=c.get('times') if c.get('override') else original;status=c.get('status','Normal')
            actual,bad=intervals(v);bad=(bad or duplicates) and not c.get('override') or bad
            if status=='Folga':planned=0
            # Do not manufacture presence: retain original evidence even when status overrides expectation.
            worked=length(actual);credit=integer(c.get('abono'),0)
            if status=='Abono':credit=max(credit,planned)
            for j in justifications:
                if j.get('technician')==eid and j.get('date')==ds and j.get('status')=='Aprovada':credit+=planned if j.get('fullDay')=='Sim' else integer(j.get('minutes'),0)
            credit=min(credit,max(0,planned-worked))
            pending=bool((status=='Falta' and worked>0) or bad or badplan or d>today or (d==today and not actual and status=='Normal') or (marks and not s and status=='Normal'))
            night=sum(night_count(a,b,mins(rules.get('nightStart','22:00')),mins(rules.get('nightEnd','05:00'))) for a,b in actual)
            # Fixed shift compares intervals; neutral/free lunch compares duration, with free lunch duration checked separately.
            extra=max(0,worked-planned);missing=max(0,planned-worked-credit);extra_parts=None
            if plan and actual and not day.get('neutral') and not day.get('freeLunch') and len(plan)==len(actual):
                before=max(0,plan[0][0]-actual[0][0]);after=max(0,actual[-1][1]-plan[-1][1])
                gapextra=max(0,(plan[-1][0]-plan[0][1])-(actual[-1][0]-actual[0][1])) if len(plan)==2 else 0
                extra=(before if rules.get('extraBefore',True) else 0)+(after if rules.get('extraAfter',True) else 0)+(gapextra if rules.get('extraLunch',True) else 0)
                extra_parts=[]
                if before and rules.get('extraBefore',True):extra_parts.append((actual[0][0],plan[0][0]))
                if after and rules.get('extraAfter',True):extra_parts.append((plan[-1][1],actual[-1][1]))
                if gapextra and rules.get('extraLunch',True):
                    for a,b in actual:
                        x=max(a,plan[0][1]);y=min(b,plan[1][0])
                        if y>x:extra_parts.append((x,y))
                missing=max(0, sum(max(0,a-x)+max(0,y-b) for (x,y),(a,b) in zip(plan,actual))-credit)
                # boundary deviations counted in tolerance, lunch can be excluded from tolerance.
                diffs=[abs(a-x) for (x,y),(a,b) in zip(plan,actual)]+[abs(b-y) for (x,y),(a,b) in zip(plan,actual)]
                if len(plan)==2 and rules.get('lunchToleranceZero',True) and (plan[0][1]!=actual[0][1] or plan[1][0]!=actual[1][0]):pass
                elif diffs and max(diffs)<=rules.get('toleranceMark',0) and sum(diffs)<=rules.get('toleranceDay',0):extra=missing=0
            elif day.get('freeLunch') and not day.get('neutral') and plan and actual:
                before=max(0,plan[0][0]-actual[0][0]);after=max(0,actual[-1][1]-plan[-1][1])
                req=plan[1][0]-plan[0][1] if len(plan)==2 else 0
                actualbr=actual[1][0]-actual[0][1] if len(actual)==2 else 0
                extra=(before if rules.get('extraBefore',True) else 0)+(after if rules.get('extraAfter',True) else 0)+(max(0,req-actualbr) if rules.get('extraLunch',True) else 0)
                missing=max(0,max(0,actual[0][0]-plan[0][0])+max(0,plan[-1][1]-actual[-1][1])+max(0,actualbr-req)-credit)
            elif day.get('neutral'):
                if extra+missing<=rules.get('toleranceDay',0):extra=missing=0
            lunch_required=plan[1][0]-plan[0][1] if len(plan)==2 else 0
            lunch_actual=actual[1][0]-actual[0][1] if len(actual)==2 else 0
            lunch_short=max(0,lunch_required-lunch_actual) if actual else 0
            if lunch_short and day.get('freeLunch') and day.get('neutral') and not rules.get('extraLunch',True):extra=max(0,extra-lunch_short)
            if status=='Feriado':extra=worked;missing=0;extra_parts=actual
            # Night allocation is a managerial estimate: actual last extra minutes, not payroll.
            extra_night=0;remain=extra
            for a,b in reversed(actual):
                n=min(remain,b-a);extra_night+=night_count(b-n,b,mins(rules.get('nightStart','22:00')),mins(rules.get('nightEnd','05:00')));remain-=n
                if remain<=0:break
            if extra_parts is not None:extra_night=min(extra,sum(night_count(a,b,mins(rules.get('nightStart','22:00')),mins(rules.get('nightEnd','05:00'))) for a,b in extra_parts))
            adj=integer(c.get('bank'),0,-1440,1440)+sum(int(x.get('minutes') or 0) for x in adjustments if x.get('technician')==eid and x.get('date')==ds)
            balance=None if pending else ((extra-missing) if rules.get('bank',True) else 0)+adj
            if balance is not None:running+=balance
            kind='holiday' if status=='Feriado' else 'sat' if d.weekday()==5 else 'sun' if d.weekday()==6 else 'work'
            rates=rules.get('rates',{}).get(kind,[50,50])
            out.append({'employee':eid,'name':e.get('name',''),'date':ds,'schedule':(s or {}).get('name','Sem escala'),'planned':planned,'plannedTimes':day['times'],'worked':worked,'night':night,'credit':credit,'adjustment':adj,'balance':balance,'running':running,'extra':None if pending else extra,'extraDay':None if pending else extra-extra_night,'extraNight':None if pending else extra_night,'missing':None if pending else missing,'normal':min(worked,planned),'marks':[p.get('date','')+' '+p.get('time','')+' '+p['type'] for p in marks],'original':original,'times':v,'pending':pending,'absence':bool(status=='Falta' or planned and not marks and not credit and not pending and not worked),'status':status if status!='Normal' else 'Inconsistente' if pending else 'Falta' if planned and not worked and not credit else 'Folga' if not planned and not worked else 'Normal','correction':c,'history':hist,'lunchShort':lunch_short,'rates':rates,'bankEnabled':rules.get('bank',True),'weeklyLimit':rules.get('weeklyLimit',2640),'compensated':day.get('compensated',False)})
    return out

def reminder(day,e,schedules,scales,marks,now):
    s,d=get_day(day,e,{x['id']:x for x in schedules},scales)
    if not s or not any(d['times']):return []
    if d.get('neutral'):return []
    seen={m.get('type') for m in marks if m.get('date')==day.isoformat() and m.get('technician')==e['id']}
    current=now.hour*60+now.minute;start=mins(d['times'][0])
    return [k+' prevista às '+t for i,(k,t) in enumerate(zip(SLOTS,d['times'])) if t and mins(t) is not None and mins(t)<=current and mins(t)>=start and k not in seen and not (d.get('freeLunch') and i in (1,2))]
