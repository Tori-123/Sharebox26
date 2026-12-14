from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader

OUT='output/pdf/Sharebox_项目简介.pdf'
pdfmetrics.registerFont(TTFont('CJK','/Library/Fonts/Arial Unicode.ttf'))
W,H=A4
c=canvas.Canvas(OUT,pagesize=A4)
c.setTitle('Sharebox 校园共享物品柜｜项目简介')
c.setAuthor('Sharebox 项目团队')
ink=colors.HexColor('#23343E'); teal=colors.HexColor('#176D70'); gray=colors.HexColor('#5B6A72')
left=47; width=W-94
c.setFillColor(teal); c.rect(0,H-12,W,12,fill=1,stroke=0)
c.setFont('Helvetica-Bold',29); c.setFillColor(teal); c.drawString(left,H-69,'Sharebox')
c.setFont('CJK',20); c.setFillColor(ink); c.drawString(left,H-103,'校园共享物品柜 · 项目简介')
c.setFont('CJK',10); c.setFillColor(gray); c.drawString(left,H-127,'三名同学共同推进的校园实践项目｜供工厂初步沟通使用')
c.setStrokeColor(colors.HexColor('#DCE5E7')); c.line(left,H-145,W-left,H-145)
y=H-166
body=ParagraphStyle('body',fontName='CJK',fontSize=10.6,leading=17,textColor=ink,wordWrap='CJK')

def para(text, space=8):
 global y
 p=Paragraph(text,body); _,h=p.wrap(width,1000); p.drawOn(c,left,y-h); y-=h+space

def section(n,title):
 global y
 y-=4
 c.setFillColor(teal); c.roundRect(left,y-17,22,19,4,fill=1,stroke=0)
 c.setFont('Helvetica-Bold',9); c.setFillColor(colors.white); c.drawCentredString(left+11,y-11,n)
 c.setFont('CJK',12.5); c.setFillColor(teal); c.drawString(left+32,y-13,title)
 y-=29

section('01','我们想做什么')
para('我们是包括席文杰在内的三名在校同学，希望一起完成一个从设计、制作到实际使用的项目，作为大学申请中的项目经历，同时锻炼动手能力和团队合作能力。Sharebox 是我们正在推进的校园共享物品柜，希望做好后能在取得学校许可的情况下投入校园试用。')
section('02','这个柜子怎么用')
para('柜子计划提供文具、纸质笔记本、便携伞等校园常用物品，根据物品类型设置出售或租借方式；同时预留一部分格口，供同学们买卖闲置物品。用户通过微信小程序查看物品、完成交易并操作对应柜门，再到柜子里存取物品。具体租借和运营规则还在完善中。')
para('我们希望它既能满足同学们临时取用物品的需要，也能让闲置物品继续被使用。项目能否达到这些效果，还需要通过后续试用来验证。',space=5)
section('03','目前做到哪一步')
para('目前已整理项目需求，并形成初步的柜体布局和材料方案。柜体暂定宽约 1 米、深约 0.45 米、高约 2 米，设置 26 个独立格口，柜门配透明观察窗，并预留电子锁和线路的安装空间。由于计划在室外使用，结构还需重点考虑防雨、防锈、排水和安装稳固。')
para('这些尺寸和结构目前用于讨论，尚未形成可直接加工的最终图纸；后续需要结合工厂的建议、实际配件和成本进一步调整，再进行样品制作与测试。',space=5)
section('04','希望工厂协助的部分')
para('希望先请您和师傅看看方案是否可行，并指导柜体、隔板和柜门的钣金切割、折弯、组装及表面处理，以及观察窗、铰链和锁具安装位置的设计。也希望了解样品制作大约需要的时间、材料和加工费用，再商量具体安排。')
para('如果条件允许，我们三人也希望到工厂学习实践，在工厂安排和师傅指导下参与适合学生的工作，了解一个产品如何从设计变成实物。小程序、电子控制和后续试用也计划由我们继续推进，并与柜体制作做好配合。',space=0)
assert y>58, y
c.setStrokeColor(colors.HexColor('#DCE5E7')); c.line(left,47,W-left,47)
c.setFillColor(gray); c.setFont('CJK',8); c.drawString(left,31,'初步项目介绍 · 具体方案、制作范围及费用待进一步沟通')
c.setFont('Helvetica',8); c.drawRightString(W-left,31,'1 / 1')
c.showPage(); c.save()
r=PdfReader(OUT)
assert len(r.pages)==1
text=r.pages[0].extract_text()
for word in ['席文杰','大学申请','26','工厂','初步项目介绍']:
 assert word in text,word
print('Created:',OUT)
print('Pages:',len(r.pages),'Bottom content y:',round(y,1),'Extracted chars:',len(text))
