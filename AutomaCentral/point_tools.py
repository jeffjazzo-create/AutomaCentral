"""Internal timekeeping estimates, deliberately not a fiscal REP-P."""
from datetime import date,datetime,timedelta
import math

def mins(v):
    if not v:return None
    p=str(v).split(':')
    if len(p)<2:return None
    try:
        h,m=int(p[0]),int(p[1])
        return h*60+m if 0<=h<24 and 0<=m<60 else None
    except ValueError:return None

def schedule_for(day,emp,schedules,scales):
    active=[x for x in scales if x.get('technician')==emp['id'] and x.get('status','Ativa')=='Ativa' and (not x.get('startDate') or x['startDate']<=day.isoformat()) and (not x.get('endDate') or day.isoformat()<=x['endDate'])]
    active.sort(key=lambda x:x.get('startDate',''),reverse=True)
    sc=active[0] if active else None
    schedule=schedules.get((sc or {}).get('schedule') or emp.get('schedule'))
    if not schedule:return None
    if sc and sc.get('cycle')=='Cíclica':
        try:
            n=int(sc.get('workDays',1));off=int(sc.get('offDays',1));delta=(day-date.fromisoformat(sc['startDate'])).days
            if n<1 or off<0 or delta<0 or delta%(n+off)>=n:return None
        except (ValueError,KeyError,TypeError):return None
    else:
        days=str((sc or {}).get('weekdays') or schedule.get('weekdays') or '0,1,2,3,4').split(',')
        if str(day.weekday()) not in days:return None
    return schedule

def expected(s):
    if not s:return 0
    a,b=mins(s.get('start')),mins(s.get('end'))
    if a is None or b is None:return 0
    duration=(b-a)%1440
    try:br=max(0,int(s.get('breakMinutes') or 0))
    except (TypeError,ValueError):br=0
    return max(0,duration-br)

def report(start,end,employees,schedules,scales,punches,justifications,adjustments):
    first,last=date.fromisoformat(start),date.fromisoformat(end)
    if last<first or (last-first).days>366:raise ValueError('Selecione um intervalo de até 367 dias')
    sched={p['id']:p for p in schedules};out=[]
    for emp in employees:
        marks=sorted([x for x in punches if x.get('technician')==emp['id'] and x.get('type') in ('Entrada','Saída','Intervalo','Retorno') and (first-timedelta(days=1)).isoformat()<=str(x.get('date',''))<=(last+timedelta(days=1)).isoformat()],key=lambda x:(x.get('date',''),x.get('time',''),x.get('recordedAt','')))
        days={};opened=None
        def bucket(d):return days.setdefault(d,{'worked':0,'marks':[],'problem':False})
        for mark in marks:
            try:t=datetime.fromisoformat(mark['date']+'T'+mark['time'])
            except (KeyError,ValueError,TypeError):continue
            d=t.date().isoformat();b=bucket(d);b['marks'].append(mark['time']+' '+mark['type'])
            if mark['type'] in ('Entrada','Retorno'):
                if opened:bucket(opened.date().isoformat())['problem']=True
                opened=t
            else:
                if not opened:b['problem']=True;continue
                diff=int((t-opened).total_seconds()//60)
                if 0<=diff<=24*60:bucket(opened.date().isoformat())['worked']+=diff
                else:bucket(opened.date().isoformat())['problem']=True
                opened=None
        if opened:bucket(opened.date().isoformat())['problem']=True
        d=first
        while d<=last:
            ds=d.isoformat();b=days.get(ds,{'worked':0,'marks':[],'problem':False})
            s=schedule_for(d,emp,sched,scales);planned=expected(s)
            approved=[j for j in justifications if j.get('technician')==emp['id'] and j.get('date')==ds and j.get('status')=='Aprovada']
            credit=0
            for j in approved:
                try:credit+=planned if j.get('fullDay')=='Sim' else max(0,int(j.get('minutes') or 0))
                except (ValueError,TypeError):pass
            credit=min(credit,max(0,planned-b['worked']))
            adj=sum(int(x.get('minutes') or 0) for x in adjustments if x.get('technician')==emp['id'] and x.get('date')==ds)
            # Missing schedule or incomplete/malformed pair is not a definitive balance.
            pending=b['problem'] or (d>=date.today()) or (not s and bool(b['marks']) and not any(x.get('id')==emp.get('schedule') for x in schedules) and not any(x.get('technician')==emp['id'] for x in scales))
            balance=None if pending else b['worked']+credit-planned+adj
            out.append({'employee':emp['id'],'name':emp.get('name',''),'date':ds,'schedule':(s or {}).get('name','Folga / sem escala'),'planned':planned,'worked':b['worked'],'credit':credit,'adjustment':adj,'balance':balance,'extra':max(0,b['worked']-planned) if not pending else None,'marks':b['marks'],'pending':pending,'absence':bool(planned and not b['marks'] and not credit and not pending)})
            d+=timedelta(days=1)
    return out

def reminder(day,emp,schedules,scales,marks,now):
    s=schedule_for(day,emp,{x['id']:x for x in schedules},scales)
    if not s:return []
    expected_marks=[('Entrada',s.get('start')),('Intervalo',s.get('breakStart')),('Retorno',s.get('breakEnd')),('Saída',s.get('end'))]
    current=now.hour*60+now.minute;seen={m.get('type') for m in marks if m.get('date')==day.isoformat() and m.get('technician')==emp['id']}
    start=mins(s.get('start'));end=mins(s.get('end'))
    return [k+' prevista às '+str(t) for k,t in expected_marks if mins(t) is not None and mins(t)<=current and k not in seen and not (start is not None and end is not None and end<start and mins(t)<start)]
