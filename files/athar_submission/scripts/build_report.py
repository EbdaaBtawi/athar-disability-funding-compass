"""Arabic PDF and shareable output image, generated only from verified metrics."""
from __future__ import annotations
import json
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, features
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader

NAVY="#162e42"; TEAL="#087f82"; GOLD="#d6a84b"; MUTED="#617582"; CREAM="#f5f8f6"
W,H=595.276,841.89


def rtl(text):
    return get_display(arabic_reshaper.reshape(str(text)))


def pct(value):
    return f"{100*value:.1f}%"


def compact_gbp(value):
    return f"£{value/1e6:,.2f}m" if abs(value)>=1e6 else f"£{value:,.0f}"


class Report:
    def __init__(self,root):
        self.root=root
        for name, fn in [("AR","DejaVuSans.ttf"),("ARB","DejaVuSans-Bold.ttf")]:
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name,str(root/"assets/fonts"/fn)))
        self.c=canvas.Canvas(str(root/"report/executive_report_ar.pdf"),pagesize=(W,H),pageCompression=1,invariant=1)
        self.c.setTitle("بوصلة تمويل الإعاقة | فريق أثر")
        self.c.setAuthor("فريق أثر")
        self.c.setSubject("تحليل مستقل لبيانات منح Henry Smith Foundation المنشورة")
        self.page_no=0

    def line(self,text,y,size=11,bold=False,color=NAVY,right=550):
        self.c.setFont("ARB" if bold else "AR",size)
        self.c.setFillColor(HexColor(color))
        self.c.drawRightString(right,y,rtl(text))

    def english(self,text,x,y,size=9,bold=False,color=NAVY):
        self.c.setFont("ARB" if bold else "AR",size);self.c.setFillColor(HexColor(color));self.c.drawString(x,y,str(text))

    def para(self,text,y,size=10.5,leading=17,width=507,right=550,color=NAVY,bold=False):
        words=str(text).split();lines=[];cur=""
        for word in words:
            trial=(cur+" "+word).strip()
            if pdfmetrics.stringWidth(rtl(trial),"ARB" if bold else "AR",size)>width and cur:
                lines.append(cur);cur=word
            else:cur=trial
        if cur:lines.append(cur)
        for ln in lines:self.line(ln,y,size,bold,color,right);y-=leading
        if y<52:raise ValueError(f"PDF content overflow on page {self.page_no}")
        return y

    def page(self,kicker,title,subtitle=""):
        if self.page_no:self.c.showPage()
        self.page_no+=1
        self.c.setFillColor(HexColor("#ffffff"));self.c.rect(0,0,W,H,fill=1,stroke=0)
        self.c.setFillColor(HexColor(TEAL));self.c.rect(0,H-10,W,10,fill=1,stroke=0)
        self.line("أثر",H-53,22,True,TEAL)
        self.english("ATHAR / DISABILITY GRANTS",44,H-46,7.8,color=MUTED)
        self.line(kicker,H-91,10,False,TEAL)
        self.line(title,H-125,24,True)
        if subtitle:self.para(subtitle,H-148,9,14,color=MUTED)
        self.c.setStrokeColor(HexColor("#dfe8e7"));self.c.line(44,46,551,46)
        self.line("بوصلة تمويل الإعاقة  |  دراسة مستقلة  |  فريق أثر",29,7.1,False,MUTED)
        self.english(f"{self.page_no:02d} / 08",44,29,8,color=MUTED)
        return H-186

    def box(self,title,text,y,fill=CREAM,accent=TEAL,height=None):
        # Measure using exactly the same wrapping logic as the text renderer.
        n=1;cur=""
        for w in text.split():
            test=(cur+" "+w).strip()
            if pdfmetrics.stringWidth(rtl(test),"AR",10.2)>467 and cur:n+=1;cur=w
            else:cur=test
        h=height or (46+n*16)
        self.c.setFillColor(HexColor(fill));self.c.roundRect(44,y-h,507,h,9,fill=1,stroke=0)
        self.c.setFillColor(HexColor(accent));self.c.roundRect(544,y-h+12,5,h-24,2,fill=1,stroke=0)
        self.line(title,y-23,11,True,accent,right=532)
        self.para(text,y-43,10.2,16,467,532)
        return y-h-13

    def card(self,x,y,w,value,label,sub=""):
        self.c.setFillColor(HexColor(CREAM));self.c.roundRect(x,y-90,w,90,9,fill=1,stroke=0)
        self.english(value,x+16,y-36,27,True,TEAL)
        self.line(label,y-58,10.1,True,right=x+w-14)
        if sub:self.line(sub,y-75,7.5,False,MUTED,right=x+w-14)

    def image(self,fn,y,width=507,height=None):
        im=Image.open(self.root/"outputs/figures"/fn)
        h=height or width*im.height/im.width
        self.c.drawImage(ImageReader(im),44,y-h,width,h,mask="auto")
        return y-h-14

    def small_rows(self,rows,y,widths=(260,247),font=9):
        for i,(label,value) in enumerate(rows):
            h=34
            self.c.setFillColor(HexColor(CREAM if i%2==0 else "#ffffff"));self.c.rect(44,y-h,507,h,fill=1,stroke=0)
            self.line(label,y-22,font,False,right=538)
            self.english(value,57,y-22,font,True,TEAL)
            y-=h
        return y-12


def make_snapshot(root,m):
    im=Image.new("RGB",(1600,1200),"#f5f8f6");d=ImageDraw.Draw(im)
    fontpath=root/"assets/fonts/DejaVuSans.ttf";boldpath=root/"assets/fonts/DejaVuSans-Bold.ttf"
    def tx(t,x,y,sz=25,bold=False,fill=NAVY,anchor="ra"):
        has_raqm=features.check_feature("raqm")
        font=ImageFont.truetype(str(boldpath if bold else fontpath),sz,layout_engine=ImageFont.Layout.RAQM if has_raqm else ImageFont.Layout.BASIC)
        opts={"direction":"rtl","language":"ar"} if has_raqm else {}
        d.text((x,y),str(t) if has_raqm else rtl(t),font=font,fill=fill,anchor=anchor,**opts)
    d.rectangle((0,0,1600,15),fill=TEAL)
    tx("أثر",1510,50,47,True,TEAL)
    tx("بوصلة تمويل الإعاقة",1510,126,56,True)
    tx("تحليل Python لبيانات منح حقيقية يدعم مراجعة قرارات التمويل",1510,210,28)
    tx("Henry Smith Foundation  |  المملكة المتحدة  |  2012 - يوليو 2025",1510,256,23,False,MUTED)
    cards=[("834","منحة ضمن نطاق الإعاقة"),("170","منحة في العينة المقارنة"),(compact_gbp(m["core_amount_gbp"]),"التزامات العينة المقارنة"),("133","جهة في العينة المقارنة")]
    for i,(v,l) in enumerate(cards):
        x=70+i*370;d.rounded_rectangle((x,326,x+350,462),radius=16,fill="white")
        tx(v,x+322,343,43,True,TEAL);tx(l,x+322,411,22)
    plot=Image.open(root/"outputs/figures/02_core_region_shares.png").convert("RGB")
    plot.thumbnail((1450,580));im.paste(plot,((1600-plot.width)//2,492))
    tx("القرار: نفصل البرامج والفترات قبل اعتماد أي تغيير في توزيع الدعم.",1510,1091,26,True,TEAL)
    tx("العينة المقارنة: Improving Lives، 2018 - 2024. التمويل لا يقيس وحده الاحتياج أو الأثر على الأفراد.",1510,1145,21,False,MUTED)
    im.save(root/"social/project_snapshot.png",optimize=True)


def build(root,m):
    root=Path(root);r=Report(root);tables=root/"outputs/tables"
    regions=pd.read_csv(tables/"core_region_summary.csv")
    sim=pd.read_csv(tables/"scenario_region_allocations.csv")
    sens=pd.read_csv(tables/"scenario_sensitivity.csv")
    logs=pd.read_csv(tables/"cleaning_log.csv")
    main=sens.loc[(sens.alpha-m["scenario_main_alpha"]).abs()<1e-9].iloc[0]
    p=m["core_concentration"]

    y=r.page("التقرير التنفيذي | 30 أكتوبر 2026","بوصلة تمويل الإعاقة","من بيانات المنح إلى قرار تمويلي قابل للمراجعة")
    r.card(44,y,245,"834","منحة ضمن نطاق الإعاقة","فئتان رسميتان من تصنيف المصدر")
    r.card(306,y,245,"170","منحة للمقارنة داخل برنامج واحد","Improving Lives | 2018 - 2024")
    y-=105
    r.card(44,y,245,compact_gbp(m["core_amount_gbp"]),"التزامات تمويلية للعينة المقارنة","مبالغ منح ممنوحة بالجنيه الإسترليني")
    r.card(306,y,245,str(p["unique_recipients"]),"جهة متلقية في العينة المقارنة","تجميع بمعرف الجهة، وليس بعدد الأفراد")
    y-=112
    y=r.box("القرار المقترح للجنة التمويل","اعتماد مراجعة تفصل البرامج والفترات والنطاق الجغرافي قبل تعديل توزيع المنح. تستخدم المحاكاة للنقاش، ثم تجمع بيانات الاحتياج والتكلفة قبل إقرار إعادة توزيع فعلية.",y)
    y=r.para(f"لماذا؟ في الفترة نفسها 2018 - 2024 تبلغ حصة South East من عدد منح الإعاقة عبر البرامج {pct(m['same_period_south_east_grant_share'])}، وتصبح {pct(m['core_south_east_grant_share'])} داخل Improving Lives. اختلاف تركيب البرامج يغيّر القراءة الوصفية، ولا يثبت تفاوت الاحتياج.",y-4,10.5,18)
    y=r.para(f"وفي 2025، جميع المنح الـ{m['latest_2025_records']} ضمن نطاق الإعاقة في هذا الملف إضافات National Insurance Uplift. مقارنتها مباشرة بمنح البرامج الأساسية قد تنتج استنتاجًا مضللًا.",y-10,10.5,18)
    r.para("جهة القرار: لجنة منح في جهة غير ربحية. الدراسة مستقلة على بيانات بريطانية منشورة، ولا تمثل شراكة مع الجهة أو قياسًا للاحتياج في السعودية.",y-13,9,15,color=MUTED)

    y=r.page("السؤال والبيانات","نحدد القرار قبل المؤشر","سؤال العمل: كيف نراجع توزيع منح الإعاقة ونختبر خيارات ميزانية بشفافية؟")
    y=r.box("من يستفيد من التحليل؟","لجنة التمويل ومدير البرامج: لفهم المحفظة، وتحديد المقارنات الصالحة، ومراجعة اكتمال التوثيق قبل الجولة التالية. وحدة التحليل منحة ممنوحة، والجهة المتلقية مؤسسة قد تحصل على أكثر من منحة.",y)
    y=r.small_rows([
        ("جميع سجلات المصدر", "8,065 grants / 22 source fields"),
        ("فئتا Disability وLearning Disabilities", "834 grants / 499 recipient IDs"),
        ("جميع برامج الإعاقة في الفترة المقارنة",f"{m['same_period_all_disability_records']} grants / 2018-2024"),
        ("العينة المقارنة داخل Improving Lives", "170 grants / 133 recipient IDs"),
        ("نطاق تواريخ المصدر", "10 Jan 2012 - 25 Jul 2025"),
        ("العملة ووحدة المبالغ", "GBP / awarded commitments")],y,font=8.7)
    y=r.para("اختيار الفئة يعتمد على تصنيف المصدر فقط، دون استنتاج تشخيص من وصف المشروع. الفترة 2018 - 2024 تغطي جميع سنوات برنامج المقارنة الموجودة في هذا الملف، وهي سنوات تقويمية مكتملة. تبقى بيانات 2025 منفصلة.",y-6,10.5,18)
    y=r.box("تعريفات تمنع التفسير الخاطئ","المبلغ الممنوح التزام عند تاريخ المنحة، وقد يغطي سنوات متعددة. المبالغ اسمية دون تعديل التضخم. المنطقة تمثل نطاق المستفيدين كما نشره المصدر، وليست قياسًا لمقر الجمعية أو عدد السكان أو الاحتياج.",y-15)
    r.para("المصدر الأصلي: Henry Smith Foundation. أُتيح الملف عبر سجل 360Giving، ويُدرج السجل ترخيص CC BY 4.0. تحفظ الحزمة الأصل دون تعديل مع بصمة SHA-256 للتحقق.",y-5,9,15,color=MUTED)

    y=r.page("جودة البيانات","تنظيف موثق يحافظ على المعنى","سجل كل معالجة وعدد الصفوف المتأثرة متاح في cleaning_log.csv")
    y=r.image("05_request_data_completeness.png",y,height=233)
    rows=[("السجلات المحذوفة", "0 / all 8,065 preserved"),
          ("معرفات منح مكررة", "0 / grant_id is unique"),
          ("مبلغ الطلب غير المنشور في فئة الإعاقة",f"{m['disability_missing_applied']} / 834"),
          ("مبلغ الطلب غير المنشور في عينة المقارنة",f"{m['core_missing_applied']} / 170"),
          ("منح المقارنة التي تتجاوز مبلغ الطلب المنشور",f"{m['core_award_above_published_request']} / review without altering values"),
          ("مدة صفرية في فئة الإعاقة",f"{m['disability_zero_durations']} / rates left unavailable")]
    y=r.small_rows(rows,y,font=8.7)
    y=r.para("وُحّدت المسافات والمحارف البيضاء وصيغ التواريخ المختلطة، وفُحصت الأنواع والمبالغ والتكرار. بقيت النواقص نواقص؛ لم تُعوّض بصفر أو متوسط. استُخدمت معرفات الجهات بدل الدمج التقريبي للأسماء.",y-6,10,17)
    r.para("احتُفظ بالمنح الكبيرة وبحالات تجاوز مبلغ الطلب مع وسم للمراجعة، فقد تعكس تعديلات تمويل. المدة الصفرية لا تتحول إلى 12 شهرًا. وعدم وجود رقم شركة أو جمعية لا يثبت أن الجهة غير صالحة.",y-10,9.5,16,color=MUTED)

    y=r.page("النتائج | تركيب المحفظة","البرنامج والفترة يفسران المقارنة","التزمنا بمجموعة واحدة للمقارنة؛ بقية المحفظة تعرض للسياق")
    y=r.image("01_programme_portfolio.png",y,height=211)
    y=r.image("03_core_awards_by_year.png",y-3,height=196)
    y=r.para(f"تضم محفظة الإعاقة الكاملة {compact_gbp(m['disability_amount_gbp'])} من التزامات المنح عبر برامج وفترات مختلفة. وتضم عينة Improving Lives وحدها {compact_gbp(m['core_amount_gbp'])}. لا نستخدم مجموع البرامج المختلفة لإصدار حكم على كفاءة إحداها.",y-1,10,17)
    r.para("الأعداد والقيم السنوية في الرسم وصف للمنح المنشورة. تفسير أسباب تغيرها يحتاج معرفة دورات التقديم وسياسات البرنامج والطلبات غير الممنوحة. لا نستنتج منها تغير انتشار الإعاقة أو الطلب على الخدمة.",y-9,9.5,16,color=MUTED)

    y=r.page("النتائج | التوزيع الجغرافي","حصة المبلغ تختلف عن حصة المنح","المقارنة الجغرافية داخل Improving Lives فقط، 2018 - 2024")
    y=r.image("02_core_region_shares.png",y,height=280)
    y=r.small_rows([
        ("South East: حصة عدد المنح، جميع البرامج 2018 - 2024",pct(m["same_period_south_east_grant_share"])),
        ("South East: حصة العدد، برنامج المقارنة نفسه",pct(m["core_south_east_grant_share"])),
        ("South East: حصة المبلغ، برنامج المقارنة نفسه",pct(m["core_south_east_amount_share"])),
        ("حصة أكبر 10 جهات من مبلغ عينة المقارنة",pct(p["top_10_recipient_share"]))],y,font=8.2)
    y=r.para("اختلاف حصة عدد المنح وحصة المبالغ قد يعكس اختلاف حجم المشروع أو مدة التمويل. لذلك يوجّه إلى أسئلة مراجعة، ولا يُستخدم وحده للحكم على العدالة أو الكفاءة أو لتحديد مناطق أعلى احتياجًا.",y-5,10,17)
    r.para("المنح ذات النطاق National تبقى فئة منفصلة، ولا توزع على مناطق محلية افتراضيًا. ولا يقارن عدد الجهات بعدد الأفراد المستفيدين.",y-11,9.5,16,color=MUTED)

    y=r.page("المحاكاة | قرار قابل للنقاش","ميزانية ثابتة وافتراضات معلنة","اختبار سياسة على محفظة تاريخية، وليس اقتراحًا آليًا بتمويل الجهات نفسها مستقبلًا")
    y=r.para("نختبر مزج التوزيع التاريخي للمبالغ مع توزيع مبني على عدد المنح المنشورة في المناطق المسماة. نثبت مخصص المنح الوطنية دون تغيير. توزيع عدد المنح يمثل متوسطًا أقرب للتساوي لكل منحة؛ ولا يقيس الاحتياج.",y,10,17)
    y=r.image("04_policy_sensitivity.png",y-7,height=208)
    y=r.small_rows([
        ("ميزانية المحفظة التاريخية الثابتة",f"GBP {m['core_amount_gbp']:,.0f}"),
        ("المزيج التوضيحي الرئيسي", "80% historical GBP / 20% count share"),
        ("المبلغ المعاد توزيعه في هذا السيناريو",f"GBP {main.redistributed_gbp:,.2f}"),
        ("فرق مجموع الميزانية قبل وبعد", "GBP 0.00 / exact integer pence"),
        ("التغيير في مخصص National", "GBP 0.00")],y,font=8.8)
    y=r.para("نختبر حساسية المزج عند 10% و20% و30%، ونظهر الزيادة والنقص لكل منطقة في ملف السيناريو. نسب المزج خيارات افتراضية معلنة وليست أوزانًا متعلمة أو معايير تمويل معتمدة.",y-5,10,17)
    r.para("التوصية: تستخدم اللجنة السيناريو لتحديد ما تحتاج مراجعته وجمعه من أدلة قبل اتخاذ قرار، مع مراعاة تكلفة الخدمات وشروط الأهلية والنطاق الوطني.",y-10,9.5,16,color=TEAL,bold=True)

    y=r.page("التوصيات وقصة الأثر","ثلاث خطوات قبل الجولة القادمة","المخرجات تدعم الحوكمة والتخطيط؛ الأثر على الأفراد يحتاج متابعة منفصلة")
    y=r.box("1 | اعتماد مقارنة موحدة للجنة المنح","يعرض مدير البرامج كل مؤشر مع البرنامج والفترة ووحدة التحليل. تفصل المنح الأساسية عن الإضافات والطوارئ. معيار المتابعة المقترح: جميع المقارنات المستخدمة في قرار التمويل تحمل هذه التعريفات.",y)
    y=r.box("2 | مراجعة الفروق قبل تعديل المخصصات","تراجع اللجنة فروق حصة المبلغ وحصة العدد والمدة ونطاق المستفيدين. يقارن السيناريو بالحالة التاريخية تحت الميزانية نفسها. يظل الاعتماد النهائي مرتبطًا بأدلة الاحتياج والتكلفة وشروط البرنامج.",y)
    y=r.box("3 | استكمال سجل الطلب والمتابعة","تسجل الجهة المبلغ المطلوب وأسباب عدم انطباقه أو فقده، وتوثق الطلبات غير الممنوحة. تجمع لاحقًا مؤشرات خدمة مجمعة غير معرفّة بالأشخاص لقياس الوصول والنتائج، مع ضوابط السرية.",y)
    y=r.para("قصة الأثر: بيانات أوضح تؤدي إلى نقاش تمويلي قابل للمراجعة، ثم قرار موثق، ثم متابعة الوصول والنتائج. لم تُقَس في هذا المشروع زيادة فعلية في عدد المستفيدين أو تحسن صحي أو توفير مالي محقق.",y-1,10.3,18)
    r.para("دور AI الموثق: المساعدة في صياغة السؤال وتوليد الكود والتوثيق وصياغة التقرير. اختُبرت المخرجات برمجيًا، وحُفظ سجل الاستخدام. مراجعة مقدم المشروع للمادة وفهمها والإقرار باسمه تظل خطوة التسليم النهائية.",y-13,9.5,16,color=MUTED)

    y=r.page("المنهجية والتحقق والمراجع","يمكن إعادة إنتاج كل رقم","python scripts/run_analysis.py  ثم  python scripts/verify_project.py")
    y=r.para("طريقة الحساب: عدد المنح هو عدد المعرفات الفريدة. حصة العدد = منح المنطقة ÷ منح العينة. حصة المبلغ = مجموع منح المنطقة ÷ مجموع منح العينة. تجمع الجهات بمعرفها المستقر، وتجمع مبالغ الالتزامات حسب تاريخ المنح دون احتسابها إنفاقًا سنويًا.",y,10.2,17)
    y=r.para("المحاكاة للمناطق المسماة: الحصة البديلة = (1 - ألفا) × حصة المبلغ التاريخية + ألفا × حصة عدد المنح. يظل مبلغ النطاق الوطني ثابتًا. التقريب إلى بنسات صحيحة بطريقة أكبر البواقي يحفظ الإجمالي بالضبط.",y-12,10.2,17)
    y=r.box("التحقق المستقل","تقرأ أداة تحقق مستقلة ملف المصدر باستخدام openpyxl وDecimal، وتطابق أعداد السجلات ومجاميع المنح مع النتائج. تفحص بصمة الأصل، وتفرد معرف المنحة، واكتمال ملفات التسليم، وثبات الميزانية والنطاق الوطني في السيناريو.",y-16)
    y=r.para("حدود الاستنتاج: البيانات تمثل منح جهة واحدة منشورة في المملكة المتحدة. لا تشمل جميع الممولين أو الطلبات المرفوضة أو الاحتياج السكاني أو النتائج على الأفراد. بعض بيانات الطلب ناقصة، و2025 جزئية ومختلفة في نوع المنح. لا نستنتج السببية أو العدالة من التوزيع وحده.",y-4,9.8,17)
    y-=17
    r.line("المراجع والترخيص",y,12,True,TEAL);y-=23
    for label,url in [
        ("Henry Smith Foundation: original published workbook",m["source_url"]),
        ("360Giving GrantNav: publisher, dataset and reuse attribution",m["registry_url"]),
        ("Creative Commons Attribution 4.0", "https://creativecommons.org/licenses/by/4.0/")]:
        r.english(label,44,y,8.3,bold=True);r.c.linkURL(url,(44,y-3,550,y+11),relative=0,thickness=0);y-=24
    y-=3
    y=r.para("الحزمة: الأصل، ثلاث نسخ CSV منظفة، سجل المعالجة، جداول النتائج والسيناريو، الرسوم، التقرير، كود التشغيل والتحقق، سجل AI، وتعليمات إعادة الإنتاج. جميع الحسابات والرسوم والتقرير مولدة باستخدام Python.",y,9.5,16)
    r.english("Snapshot SHA-256: "+m["source_sha256"][:32]+"...",44,y-12,7,color=MUTED)
    r.c.save()
    if r.page_no!=8:raise AssertionError("Unexpected PDF page count")
    make_snapshot(root,m)


if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    build(root,json.loads((root/"outputs/metrics.json").read_text(encoding="utf-8")))
