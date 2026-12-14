from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

src=Path('output/documents/Sharebox_项目计划书_v0.1.md')
s=src.read_text().replace('2026年12月8日','2026年12月9日').replace('项目团队：你、席文杰及另一位同学','项目团队：项目发起人、席文杰及另一位同学')
src.write_text(s)
out=Path('output/pdf/Sharebox_项目计划书_v0.1.pdf')
pdfmetrics.registerFont(TTFont('CJK','/Library/Fonts/Arial Unicode.ttf'))
W,H=A4
teal=colors.HexColor('#176D70'); ink=colors.HexColor('#23343E'); gray=colors.HexColor('#64727B'); line=colors.HexColor('#DCE5E7')
styles={
 'title':ParagraphStyle('title',fontName='CJK',fontSize=21,leading=29,textColor=teal,spaceAfter=16,keepWithNext=True,wordWrap='CJK'),
 'h2':ParagraphStyle('h2',fontName='CJK',fontSize=15,leading=22,textColor=ink,spaceAfter=12,keepWithNext=True,wordWrap='CJK'),
 'h3':ParagraphStyle('h3',fontName='CJK',fontSize=12,leading=18,textColor=teal,spaceBefore=7,spaceAfter=5,keepWithNext=True,wordWrap='CJK'),
 'body':ParagraphStyle('body',fontName='CJK',fontSize=10.4,leading=16,textColor=ink,spaceAfter=8,wordWrap='CJK'),
 'bullet':ParagraphStyle('bullet',fontName='CJK',fontSize=10.4,leading=16,textColor=ink,leftIndent=11,firstLineIndent=-9,spaceAfter=5,wordWrap='CJK'),
 'cell':ParagraphStyle('cell',fontName='CJK',fontSize=9.3,leading=14.2,textColor=ink,wordWrap='CJK'),
 'th':ParagraphStyle('th',fontName='CJK',fontSize=9.3,leading=14.2,textColor=teal,wordWrap='CJK'),
 'small':ParagraphStyle('small',fontName='CJK',fontSize=8,leading=12,textColor=gray,spaceAfter=5,wordWrap='CJK'),
}

def p(txt,key='body'):
 return Paragraph(escape(txt),styles[key])

def make_table(lines):
 rows=[]
 for ln in lines:
  cells=[x.strip() for x in ln.strip().strip('|').split('|')]
  if all(re.fullmatch(r':?-+:?',x) for x in cells): continue
  rows.append(cells)
 n=len(rows[0]); usable=W-88
 if n==4: widths=[usable*.14,usable*.15,usable*.37,usable*.34]
 elif n==3:
  lens=[sum(len(row[j]) for row in rows) for j in range(n)]
  if len(rows)>7: widths=[usable*.25,usable*.29,usable*.46]
  else: widths=[usable*.23,usable*.39,usable*.38]
 else: widths=[usable/n]*n
 data=[[p(cell,'th' if i==0 else 'cell') for cell in row] for i,row in enumerate(rows)]
 t=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
 t.setStyle(TableStyle([
  ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#EAF3F3')),
  ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
  ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
  ('LINEBELOW',(0,0),(-1,0),.7,line),('LINEBELOW',(0,1),(-1,-1),.35,line),
  ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F8FAFA')]),
 ]))
 return t

pages=s.split('<!-- page -->')
story=[]
for j,section in enumerate(pages):
 if j: story.append(PageBreak())
 lines=section.strip().splitlines(); i=0
 while i<len(lines):
  txt=lines[i].strip()
  if not txt: i+=1; continue
  if txt.startswith('|'):
   block=[]
   while i<len(lines) and lines[i].strip().startswith('|'): block.append(lines[i]); i+=1
   story.extend([make_table(block),Spacer(1,8)]); continue
  if txt.startswith('### '): story.append(p(txt[4:],'h3'))
  elif txt.startswith('## '): story.append(p(txt[3:],'h2'))
  elif txt.startswith('# '): story.append(p(txt[2:],'title'))
  elif txt.startswith('- '): story.append(p('• '+txt[2:],'bullet'))
  elif re.match(r'^\d+\. ',txt): story.append(p(txt,'bullet'))
  elif txt.startswith('编写依据：'): story.append(p(txt,'small'))
  else: story.append(p(txt))
  i+=1

def decorate(c,doc):
 c.saveState()
 c.setTitle('Sharebox 校园共享物品柜 项目计划书 v0.1')
 c.setAuthor('Sharebox 项目团队')
 c.setFillColor(teal); c.rect(0,H-8,W,8,fill=1,stroke=0)
 c.setFont('Helvetica-Bold',10); c.drawString(44,H-32,'Sharebox')
 c.setFillColor(gray); c.setFont('CJK',8); c.drawRightString(W-44,H-32,'项目计划书 / 讨论稿 v0.1')
 c.setStrokeColor(line); c.line(44,42,W-44,42)
 c.setFillColor(gray); c.setFont('CJK',8); c.drawString(44,27,'2026.12.09 · 建议排期与指标需由团队确认')
 c.setFont('Helvetica',8); c.drawRightString(W-44,27,f'{doc.page} / {len(pages)}')
 c.restoreState()

doc=SimpleDocTemplate(str(out),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=59,bottomMargin=57,title='Sharebox 项目计划书')
doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
r=PdfReader(str(out)); print('pages',len(r.pages),'expected',len(pages),'source_chars',len(s),'bytes',out.stat().st_size)
for i,page in enumerate(r.pages):
 text=page.extract_text(); print(i+1,len(text),text[30:75].replace('\n',' '))
assert len(r.pages)==len(pages), 'Unexpected overflow page'
for term in ['席文杰','5000','260','12周','大学申请']:
 assert term in ''.join(x.extract_text() for x in r.pages), term
