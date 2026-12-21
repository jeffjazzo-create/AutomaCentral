"""Versioned field checklists with encrypted photo evidence."""
import uuid,base64,io
from PIL import Image,ImageOps
TYPES=('Conformidade','Texto','Número','Escolha única','Foto','Data')
def template(d):
    sections=d.get('sections',[])
    if not str(d.get('name','')).strip() or not isinstance(sections,list) or not 1<=len(sections)<=30:raise ValueError('Informe nome e tópicos')
    total=0;out=[];ids=set()
    for s in sections:
        if not str(s.get('name','')).strip() or not isinstance(s.get('items'),list) or not s['items']:raise ValueError('Tópico sem nome ou itens')
        items=[]
        for x in s['items']:
            total+=1;id=str(x.get('id') or uuid.uuid4().hex)
            if total>100 or id in ids or not str(x.get('name','')).strip() or x.get('type') not in TYPES:raise ValueError('Item inválido ou limite de 100')
            ids.add(id);opts=[str(o)[:120] for o in x.get('options',[]) if str(o).strip()][:20]
            if x['type']=='Escolha única' and not opts:raise ValueError('Informe opções da pergunta')
            items.append({'id':id,'name':str(x['name'])[:200],'type':x['type'],'required':bool(x.get('required')),'photoRequired':bool(x.get('photoRequired')),'options':opts})
        out.append({'name':str(s['name'])[:120],'items':items})
    return {'name':str(d['name'])[:150],'sections':out}
def photo(raw):
    b=base64.b64decode(raw,validate=True)
    if len(b)>4_000_000:raise ValueError('Foto muito grande')
    im=Image.open(io.BytesIO(b))
    if im.width*im.height>20_000_000:raise ValueError('Imagem muito grande')
    im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((1280,1280));out=io.BytesIO();im.save(out,format='JPEG',quality=80);return out.getvalue()
def answers(run,submitted,complete):
    if not isinstance(submitted,dict):raise ValueError('Respostas inválidas')
    old=run.get('answers',{});out={}
    for section in run['sections']:
        for q in section['items']:
            id=q['id'];v=submitted.get(id,{});prior=old.get(id,{})
            value=str(v.get('value',''))[:4000];note=str(v.get('note',''))[:3000];files=prior.get('photos',[])
            if q['type']=='Conformidade' and value not in ('','Conforme','Não conforme','Não aplicável'):raise ValueError('Resposta inválida')
            if q['type']=='Escolha única' and value and value not in q['options']:raise ValueError('Opção inválida')
            if q['type']=='Número' and value:
                import math
                if not math.isfinite(float(value)):raise ValueError('Número inválido')
            if complete and q['required'] and not (files if q['type']=='Foto' else value):raise ValueError('Preencha: '+q['name'])
            if complete and q['photoRequired'] and value!='Não aplicável' and not files:raise ValueError('Foto obrigatória: '+q['name'])
            if complete and value=='Não conforme' and not note.strip():raise ValueError('Justifique: '+q['name'])
            out[id]={'value':value,'note':note,'photos':files}
    return out
