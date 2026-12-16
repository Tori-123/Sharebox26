"""Author the self-contained factory PDF. No external links or attachments."""

from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT = "FactoryCJK"
INK, MUTED, TEAL = "#183D52", "#546D7C", "#187E87"
PAGE_W, PAGE_H = A4
WIDTH = PAGE_W - 84


def build_pdf(target, model, assets):
    pdfmetrics.registerFont(TTFont(FONT, "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"))
    styles = {
        "title": ParagraphStyle("title", fontName=FONT, fontSize=21, leading=29, textColor=colors.HexColor(INK), spaceAfter=10, wordWrap="CJK"),
        "h": ParagraphStyle("heading", fontName=FONT, fontSize=12, leading=18, textColor=colors.HexColor(TEAL), spaceBefore=10, spaceAfter=7, wordWrap="CJK"),
        "body": ParagraphStyle("body", fontName=FONT, fontSize=10, leading=15.5, textColor=colors.HexColor(INK), spaceAfter=8, wordWrap="CJK"),
        "note": ParagraphStyle("note", fontName=FONT, fontSize=8.6, leading=12.5, textColor=colors.HexColor(MUTED), spaceAfter=7, wordWrap="CJK"),
        "cell": ParagraphStyle("cell", fontName=FONT, fontSize=9, leading=13.2, textColor=colors.HexColor(INK), wordWrap="CJK"),
        "smallcell": ParagraphStyle("smallcell", fontName=FONT, fontSize=8.4, leading=11.3, textColor=colors.HexColor(INK), wordWrap="CJK"),
        "caption": ParagraphStyle("caption", fontName=FONT, fontSize=8.6, leading=12.5, textColor=colors.HexColor(MUTED), alignment=TA_CENTER, spaceAfter=8, wordWrap="CJK"),
    }
    story = []

    def para(text, style="body"):
        return Paragraph(escape(str(text)).replace("\n", "<br/>"), styles[style])

    def text(value, style="body"):
        story.append(para(value, style))

    def heading(number, title, intro=None):
        text(number + "  " + title, "title")
        if intro:
            text(intro)

    def table(rows, widths=None, dense=False, row_heights=None):
        cellstyle = "smallcell" if dense else "cell"
        t = Table([[para(value, cellstyle) for value in row] for row in rows],
                  colWidths=widths, rowHeights=row_heights, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#E7F1F4")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F6F9FB")]),
            ("LINEBELOW", (0,0), (-1,0), .7, colors.HexColor("#9DBCC8")),
            ("LINEBELOW", (0,1), (-1,-1), .3, colors.HexColor("#DFE8ED")),
            ("LEFTPADDING", (0,0), (-1,-1), 7), ("RIGHTPADDING", (0,0), (-1,-1), 7),
            ("TOPPADDING", (0,0), (-1,-1), 6 if not dense else 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 6 if not dense else 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 7))

    def picture(path, max_width, max_height):
        from PIL import Image as PILImage
        with PILImage.open(path) as img:
            w, h = img.size
        scale = min(max_width/w, max_height/h)
        result = Image(str(path), width=w*scale, height=h*scale)
        result.hAlign = "CENTER"
        return result

    # 1. Include the former README explanation directly in the PDF.
    heading("01", "项目说明与工厂职责")
    text("这个产品要做什么", "h")
    text("Sharebox26是一台用于校园室外的共享物品柜，提供物品销售、租借和校内用户自主交易。网站展示商品，小程序完成交易、付款和开锁。柜内分为其他物品、用户商品、折叠伞和纸质笔记本四区。")
    text("本次工厂负责的部分：机械空件", "h")
    table([
        ["工厂负责", "数量", "交付内容与范围"],
        ["外壳及承力框架", "1套", "镀锌钢板外壳、框架、400 mm高底座空舱、排水顶面及必要检修开口；完成金属加工、防腐和表面处理。"],
        ["独立格口柜体", "26个", "A区12格、T区6格、B区4格、C区4格；分别加工，保证净空间，保留定位、可拆螺接、机械支承及雨伞区结构隔水。"],
        ["PC柜门及配合结构", "26扇", "连续户外PC整板，中央透明、四周用途色；含固定门框、铰链、限位、密封和必要机械连接。"],
    ], [118, 39, WIDTH-157])
    text("项目团队负责的部分：后装与系统", "h")
    table([
        ["团队负责", "工作内容"],
        ["电子与灯具", "另行采购和安装锁、门位置传感器、LED灯及灯槽/柔光罩、电子板、电源和线束；完成接线、供电及系统联调。"],
        ["软件与现场", "小程序、网站、数据库及控制程序由团队负责；现场基础安装和最终整柜组合由团队另行安排。"],
    ], [118, WIDTH-118])
    text("双方如何配合与交付", "h")
    text("工厂先完成外框及各格金属件的焊接、去毛刺、防腐与表面处理，再做空件机械试装，检查定位、柜门开闭、固定和独立抽出。柜体、柜门及机械件按格号交付，并附确认后的机械图纸、零件清单和检查记录。")
    text("团队在柜外装好各格的锁、灯和短线束后，再将模块螺接入整体外框。因此各格不能永久焊死在外壳中。工厂不采购或安装内部器件，但需按团队提供并确认的部件图，配合预留机械安装面及孔位。")
    text("尺寸和三维图如何使用", "h")
    text("B01～B04净深500 mm，其余22格约320 mm；外形暂估1000 W×600 D×2000 H mm，含400 mm高底座。后续页面直接列出尺寸、材料、装配和待确认参数。", "note")
    text("本包三维图只显示工厂负责的机械部分，内部锁、灯和电子器件未纳入。板厚、孔位、公差、安装耳、紧固件与密封尚需确认，不能按示意形体直接下料。", "note")
    story.append(PageBreak())

    # 2. Overall drawing, cropped to avoid repository references and file lists.
    heading("02", "总体外形与分层", "坐标基准：正面左下地面为原点；X向右，Z向上。正面坐标用于定位格口模数，尚非柜门下料或安装孔位。")
    story.append(picture(assets["dimension"], WIDTH, 490))
    text("外形暂估1000宽×600深×2000高；底座400高已包含在2000总高内。", "caption")
    text("从下到上：底座空舱 → B/C下层 → T用户商品中层 → A其他物品上层 → 标识与排水顶面协调区。", "body")
    text("最大外包络还需考虑顶面收边、排水与检修。600 mm外深仅沿用现有空间预留推导，最终以工厂剖面确认。", "note")
    story.append(PageBreak())

    # 3. Five module types, plus all dimension chains.
    heading("03", "格口规格与尺寸链", "尺寸顺序统一为W×H×D（宽×高×深）。模数是格口分配空间；净空间是完成壁板、折边、密封和后装预留后的连续可用空间。")
    table([
        ["类型", "数量", "单格模数W×H", "目标净空间W×H×D"],
        ["A 其他物品", "12", "225×140", "175×100×320"],
        ["T 上排小格", "4", "225×200", "185×150×320"],
        ["T 下排大格", "2", "460×200", "420×150×320"],
        ["B 折叠伞", "4", "200×210", "150×160×500"],
        ["C 纸质笔记本", "4", "250×210", "200×160×320"],
    ], [115, 38, 139, WIDTH-292])
    text("高度链", "h")
    table([
        ["离地范围", "高度", "用途"],
        ["0～400", "400", "底座空舱"], ["400～820", "420", "B/C下层各2×2"],
        ["820～840", "20", "横向结构预留"], ["840～1240", "400", "T中层，上4小/下2大"],
        ["1240～1260", "20", "横向结构预留"], ["1260～1680", "420", "A上层，4列×3行"],
        ["1680～2000", "320", "标识与排水顶面协调区"],
    ], [125, 55, WIDTH-180], dense=True)
    text("宽度链", "h")
    text("A：50＋4×225＋50＝1000。\nT上排：30＋4×225＋10＋20＋10＋30＝1000；下排：30＋2×460＋20＋30＝1000。\nB/C：30＋2×200＋20＋2×250＋50＝1000。", "note")
    text("深度链与关键余量", "h")
    text("B区：门体20＋前部预留30＋可用500＋后部预留40＋背部余量10＝暂估外深600。其余22格可用深度320，比B少180；差额不计商品净深。\n20 mm分隔及各预留不是已选板厚。T上排10 mm安装带、A小门高度、C区B5门洞，以及T包装深320与净深320的零余量均需复核。", "note")
    story.append(PageBreak())

    # 4. Every cell is listed explicitly, with coordinates and center heights.
    heading("04", "26格逐格定位与净尺寸", "单位mm。X为格口模数左边，Z为模数下边离地高度；门中心为取放位置参考，不是锁孔高度。")
    rows = [["门号", "用途", "X", "Z", "模数W×H", "净空间W×H×D", "门中心"]]
    uses = {"A":"其他物品", "T":"用户商品", "B":"折叠伞", "C":"纸本"}
    def fmt(n):
        return str(int(n)) if float(n).is_integer() else str(n)
    for c in sorted(model["cells"], key=lambda c:c["id"]):
        rows.append([c["id"], uses[c["zone"]], fmt(c["x"]), fmt(c["z"]),
                     fmt(c["module_width"])+"×"+fmt(c["module_height"]), "×".join(map(fmt,c["clear"])),
                     fmt(c["z"]+c["module_height"]/2)])
    table(rows, [39,60,37,45,91,148,WIDTH-420], dense=True, row_heights=[25]+[19.2]*26)
    text("模数、净尺寸和柜门实际轮廓分别确认。工厂须在正式图纸中给出壁板、门框、折边、密封、机械连接及后装接口的占位；不能把模数直接当作门叶或内胆外形下料。", "note")
    text("净空间矩形体积合计232 L，仅用于几何核对，不表示承重或实际库存。各格与柜门交付时保持同号标识。", "note")
    story.append(PageBreak())

    # 5. Materials, doors, weatherproof shell and wet compartments.
    heading("05", "材料、柜门与防雨结构")
    table([
        ["项目", "工厂需落实的加工要求"],
        ["外壳与框架", "镀锌钢板＋户外涂层。工厂提出材料牌号、板厚、框架截面和加强；完成切口/焊口防腐、去毛刺及表面处理。触及边缘应倒钝或包覆。"],
        ["独立格口柜体", "分别制作底/顶/左右壁及后挡面，保留定位、安装耳和可拆螺接。独立壁板、折边及接缝不能侵占目标净空间。"],
        ["PC整片柜门", "连续户外透明PC整板，中央清晰透明。提供牌号、厚度、UV属性及加工工艺，复核门片挠度/下垂及局部机械加强。"],
        ["门体配合", "固定门框、铰链、限位、门缝和密封压合须有剖面，并能独立拆换。锁等后装件由团队提供确认外形/孔位，工厂只配合机械安装面。"],
        ["外部防雨", "室外可能直接淋雨，门周、模块接缝、外壳接缝及检修盖共同考虑防雨。螺接或装一圈胶条不等于整柜防雨已验证。"],
        ["排水顶面", "尽量贴近柜体，以坡面向侧后方导水；坡度、高差、出口、滴水边、收边与清理路径待工厂深化。不能将3D占位平面直接当正式平顶下料。"],
        ["湿伞与底座", "B区设置可拆接水/清理构造，与C纸本区和底座空舱实体隔水。水不能进入其他格或底座，出口和隔水做法须剖面确认。底座按空舱交付。"],
    ], [100, WIDTH-100])
    text("四组用途色：只在门板四周，中央保持透明", "h")
    table([
        ["用途", "门号", "数量", "门边颜色"],
        ["其他物品", "A01～A12", "12", "蓝"], ["用户商品", "T01～T06", "6", "紫"],
        ["折叠伞", "B01～B04", "4", "绿"], ["纸质笔记本", "C01～C04", "4", "黄"],
    ], [135, 140, 55, WIDTH-330], dense=True)
    text("PC厚度、实际色卡、边带宽度与可选局部磨砂工艺需样片确认。示意颜色不是加工色号；整门不能改为有色半透明板。", "note")
    story.append(PageBreak())

    # 6. Single mechanical assembly procedure, with exploded illustration.
    heading("06", "分格加工、机械试装与交付", "外框和各格独立完成机械加工。工厂先做空件试装，团队之后在柜外装配配件并接线，再将各格螺接入框。")
    story.append(picture(assets["exploded"], WIDTH, 360))
    text("机械模块分解示意：位移只表示可拆关系，不是已验证的抽出净距。", "caption")
    table([
        ["顺序", "工厂工作与检查"],
        ["1", "确认机械图：尺寸、材料/厚度、孔位、公差、连接与密封剖面。"],
        ["2", "加工外框与格口金属件：焊接、去毛刺、防腐及表面处理先完成。各格不得永久焊死在外框上。"],
        ["3", "制作PC门及机械配合件：确认色样/中央透明、铰链/限位、门缝、密封和局部加强。"],
        ["4", "26格空件试装：核对定位、螺接、前后支承、装入/抽出及工具可达；检查净空间和门洞。"],
        ["5", "按格号交付：柜体、柜门及机械件标号，附图纸、零件清单与机械检查记录；包装与交付形式先确认。"],
    ], [43, WIDTH-43], dense=True)
    text("锁、灯、电子板、电源及线束由团队后装。没有团队确认的部件图时，工厂不按3D示意块开孔；机械结构应保留后续安装和独立拆换条件。", "note")
    story.append(PageBreak())

    # 7. All unresolved production parameters and mechanical acceptance in one place.
    heading("07", "加工参数确认与交付检查", "下列项目在正式加工图中逐项明确。尺寸影响或结构变化先列原因给团队确认，不自行缩小净空间。")
    table([
        ["待确认参数", "工厂需提供的数据或图纸"],
        ["最终外包络与框架", "总装/三视图/剖面、顶面收边、检修与装配空间、框架截面/加强和前后支承。"],
        ["钢板与表面处理", "材料牌号、板厚、折弯/焊接、切口及焊口防腐、户外涂层与倒钝处理。"],
        ["PC门及机械件", "PC产品/厚度/UV、四色样片与边带工艺、铰链/限位/门缝、局部加强。"],
        ["模块连接与公差", "安装耳、定位、螺栓/防松、孔位、公差、工具空间及模块装入/抽出路径。"],
        ["密封与结构隔水", "门/模块/检修盖密封压合，顶面坡度/出口/滴水边，B区接水、清理和实体隔水剖面。"],
        ["后装件接口", "按团队确认的外形/孔位预留机械安装面。未经确认不从模型提取孔位；工厂不安装内部器件。"],
    ], [119, WIDTH-119])
    text("机械检查记录至少包含", "h")
    table([
        ["检查对象", "需记录的结果"],
        ["26个格口", "格号、图纸版本、实测净宽/高/深、门洞；B为500深，其余按320深目标核对。"],
        ["柜门与结构", "开闭/限位、密封与隔水配合、模块定位/螺接/独立拆换、外观/倒钝/涂层。"],
        ["交付资料", "确认后的总装/剖面及五类柜体/门图、展开/折弯/孔位/公差、机械零件清单、问题整改和检验人/日期。"],
    ], [119, WIDTH-119])
    text("关键复核：T上排10 mm安装带、A小门高度、C区B5门洞/抓取，以及T包装深320与净深320的零余量。未实测的项目不填写通过。", "note")
    text("三维模型的查看方式", "h")
    text("文件夹内的3d-model/cabinet-3d.html可直接用浏览器打开，拖动旋转、滚轮缩放，点击“模块分解”查看组合。cabinet-layout.scad可用OpenSCAD打开。两者均只包含机械结构，不代替正式孔位、公差或展开图。", "note")

    def page_frame(canvas, doc):
        canvas.saveState()
        canvas.setFont(FONT, 8)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(42, PAGE_H-30, "SHAREBOX26  |  工厂机械加工资料")
        canvas.setStrokeColor(colors.HexColor("#D9E5EB"))
        canvas.line(42, PAGE_H-39, PAGE_W-42, PAGE_H-39)
        canvas.line(42, 32, PAGE_W-42, 32)
        canvas.drawString(42, 19, "尺寸单位 mm；待确认参数按批准图纸执行")
        canvas.drawRightString(PAGE_W-42, 19, str(doc.page))
        canvas.restoreState()

    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=42, rightMargin=42,
                            topMargin=56, bottomMargin=43, title="Sharebox26 工厂机械加工资料", author="Sharebox26")
    doc.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
    return target
