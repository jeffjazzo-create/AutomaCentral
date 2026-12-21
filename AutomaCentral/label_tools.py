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
