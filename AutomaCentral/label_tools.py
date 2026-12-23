"""Exact 60 x 40 mm stock label. QR holds only the existing tracking ID."""
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF,renderSVG

def code(lot):
    return lot.get('labelCode') or ('LT-'+lot['id'].replace('-','')[:16].upper())

def qr_drawing(lot,size=24*mm):
    widget=QrCodeWidget(code(lot),barLevel='M',barBorder=4)
    x1,y1,x2,y2=widget.getBounds()
    d=Drawing(size,size,transform=[size/(x2-x1),0,0,size/(y2-y1),0,0])
    d.add(widget)
    return d

def qr_svg(lot):
    return renderSVG.drawToString(qr_drawing(lot)).encode()

def label_pdf(lot,product):
    b=BytesIO();c=canvas.Canvas(b,pagesize=(60*mm,40*mm),pageCompression=1)
    c.setTitle('Etiqueta estoque 60x40 mm')
    def fit(value,x,y,width,font='Helvetica',size=7,minsize=5):
        value=str(value or '—').replace('\n',' ').replace('\r',' ')
        while size>minsize and stringWidth(value,font,size)>width:size-=.25
        if stringWidth(value,font,size)>width:
            while value and stringWidth(value+'...',font,size)>width:value=value[:-1]
            value+='...'
        c.setFont(font,size);c.drawString(x*mm,y*mm,value)
    fit(product.get('name') or lot.get('name'),2,35.5,56*mm,'Helvetica-Bold',10,6)
    c.setLineWidth(.35);c.line(2*mm,33.5*mm,58*mm,33.5*mm)
    renderPDF.draw(qr_drawing(lot,26*mm),c,31.5*mm,6.5*mm)
    fit('CÓD. INTERNO',2,30,29*mm,'Helvetica-Bold',6)
    fit(product.get('sku'),2,26.5,29*mm,'Helvetica-Bold',8)
    fit('LOTE: '+str(lot.get('lot') or '—'),2,22.2,29*mm,size=7)
    fit('SÉRIE: '+str(lot.get('serial') or '—'),2,18,29*mm,size=7)
    fit('ENTRADA: '+str(lot.get('entryDate') or '—'),2,13.8,29*mm,size=7)
    if lot.get('expiry'):fit('VALIDADE: '+str(lot['expiry']),2,9.6,29*mm,size=7)
    fit(code(lot),2,3,56*mm,'Helvetica-Bold',7)
    c.showPage();c.save();return b.getvalue()

def os_equipment_pdf(order,client,copies,link,size='60x40'):
    """One PDF page per label; QR opens the authenticated OS, not customer data."""
    dimensions={'60x40':(60,40),'80x50':(80,50)}
    if size not in dimensions:raise ValueError('Tamanho inválido')
    eq=order.get('equipmentRows') or ([{'name':order.get('equipment'),'serial':order.get('serial'),'defect':order.get('description')}] if order.get('equipment') else [])
    if not isinstance(copies,list) or len(copies)!=len(eq) or any(type(n) is not int or n<0 or n>50 for n in copies) or not 1<=sum(copies)<=200:raise ValueError('Selecione de 1 a 200 etiquetas (até 50 por equipamento)')
    w,h=dimensions[size];qrsize=25 if w==60 else 29
    b=BytesIO();c=canvas.Canvas(b,pagesize=(w*mm,h*mm),pageCompression=1)
    c.setTitle('Etiquetas de equipamento - OS '+str(order.get('number') or order.get('name','')))
    qr=QrCodeWidget(link,barLevel='M',barBorder=4);x1,y1,x2,y2=qr.getBounds()
    drawing=Drawing(qrsize*mm,qrsize*mm,transform=[qrsize*mm/(x2-x1),0,0,qrsize*mm/(y2-y1),0,0]);drawing.add(qr)
    def clean(v):return ' '.join(str(v or '—').split())
    def fit(v,x,y,width,font='Helvetica',size=7,minimum=5.5):
        v=clean(v)
        while size>minimum and stringWidth(v,font,size)>width*mm:size-=.25
        if stringWidth(v,font,size)>width*mm:
            while v and stringWidth(v+'…',font,size)>width*mm:v=v[:-1]
            v+='…'
        c.setFont(font,size);c.drawString(x*mm,y*mm,v)
    def defect(v,x,y,width,max_lines):
        size=6.5 if w==60 else 7.5;words=clean(v).split(' ');lines=[];line=''
        for word in words:
            while stringWidth(word,'Helvetica',size)>width*mm:
                n=1
                while n<len(word) and stringWidth(word[:n+1],'Helvetica',size)<=width*mm:n+=1
                if line:lines.append(line);line=''
                lines.append(word[:n]);word=word[n:]
            candidate=(line+' '+word).strip()
            if stringWidth(candidate,'Helvetica',size)>width*mm:
                lines.append(line);line=word
            else:line=candidate
        if line:lines.append(line)
        for i,line in enumerate(lines[:max_lines]):
            fit(line+('…' if i==max_lines-1 and len(lines)>max_lines else ''),x,y-i*3,width,size=size,minimum=size)
    for equip,n in zip(eq,copies):
        for _ in range(n):
            fit('OS '+str(order.get('number') or order.get('name','')),2,h-4,w-4,'Helvetica-Bold',11,7)
            fit(equip.get('name'),2,h-8,w-4,'Helvetica-Bold',8,6)
            c.setLineWidth(.35);c.line(2*mm,(h-10)*mm,(w-2)*mm,(h-10)*mm)
            qr_x=w-qrsize-1;renderPDF.draw(drawing,c,qr_x*mm,4*mm)
            textw=qr_x-3
            fit('Cliente: '+clean(client.get('name')),2,h-14,textw)
            fit('Série: '+clean(equip.get('serial')),2,h-18,textw)
            dt=str(order.get('date') or '')[:10]
            if len(dt)==10 and dt[4]=='-':dt=dt[8:10]+'/'+dt[5:7]+'/'+dt[0:4]
            fit('Entrada: '+clean(dt),2,h-22,textw)
            fit('Defeito:',2,h-26,textw,'Helvetica-Bold',7)
            defect(equip.get('defect') or order.get('description'),2,h-29,textw,3 if h==40 else 5)
            fit('Abrir OS',qr_x+3,2,qrsize-3,'Helvetica-Bold',6)
            c.showPage()
    c.save();return b.getvalue()
