"""Package the verified project and an optional static file-directory page.

This is a presentation/download layer. It performs no analytical calculations.
"""
from pathlib import Path
import argparse
import hashlib
import html
import json
import shutil
import zipfile
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]


def files(root):
    return sorted(p for p in root.rglob("*") if p.is_file() and not any(q.startswith(".") or q=="__pycache__" for q in p.relative_to(root).parts) and p.suffix!=".pyc")


def package(output,site=None,url=""):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    check=json.loads((ROOT/"outputs/validation/independent_verification.json").read_text())
    if check["status"]!="passed":raise ValueError("Only a verified project may be packaged")
    m=json.loads((ROOT/"outputs/metrics.json").read_text(encoding="utf-8"))
    config=json.loads((ROOT/"config.json").read_text(encoding="utf-8"))
    if url:
        config["project_url"]=url
        (ROOT/"config.json").write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding="utf-8")
        form=ROOT/"submission/form_fields_ar.md"
        text=form.read_text(encoding="utf-8")
        start="**رابط مجلد المشروع النهائي:**"
        first=text.index(start);last=text.index("\n\n",first)
        text=text[:first]+start+" "+url+text[last:]
        form.write_text(text,encoding="utf-8")
    included=[p for p in files(ROOT) if p.name!="MANIFEST.sha256"]
    manifest="\n".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(ROOT).as_posix() for p in included)+"\n"
    (ROOT/"MANIFEST.sha256").write_text(manifest,encoding="utf-8")
    archive=output/"athar-project-final.zip"
    included=files(ROOT)
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in included:
            info=zipfile.ZipInfo("athar_submission/"+p.relative_to(ROOT).as_posix(),date_time=(2026,10,30,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    pdf=output/"athar-executive-report-ar.pdf";png=output/"athar-project-snapshot.png"
    shutil.copyfile(ROOT/"report/executive_report_ar.pdf",pdf)
    shutil.copyfile(ROOT/"social/project_snapshot.png",png)
    if site:
        dist=Path(site)/"dist";dist.mkdir(parents=True,exist_ok=True)
        dest=dist/"files/athar_submission"
        if dest.exists():shutil.rmtree(dest)
        for p in included:
            target=dest/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
        for p in [archive,pdf,png]:shutil.copyfile(p,dist/"files"/p.name)
        entries={}
        for p in included:
            rel=p.relative_to(ROOT);group=rel.parts[0] if len(rel.parts)>1 else "ملفات البداية"
            size=p.stat().st_size;size_label=f"{size/1024/1024:.1f} MB" if size>=1024*1024 else f"{max(1,round(size/1024))} KB"
            entry=f'<a class="file" href="files/athar_submission/{quote(rel.as_posix())}" download><span dir="ltr">{html.escape(rel.as_posix())}</span><small>{size_label}</small></a>'
            entries.setdefault(group,[]).append(entry)
        listing="".join(f'<details {"open" if g=="ملفات البداية" else ""}><summary>{html.escape(g)} <span>{len(v)} ملفات</span></summary><div class="file-list">{"".join(v)}</div></details>' for g,v in entries.items())
        post=(ROOT/"social/x_post_ar.txt").read_text(encoding="utf-8").strip()
        intent="https://twitter.com/intent/tweet?text="+quote(post)
        x_post_url=config.get("x_post_url", "")
        if x_post_url:
            post_section=f'''<section id="post" class="post"><div class="section-head"><div><span class="eyebrow">رابط مقدم من صاحب المشروع</span><h2>منشور المشروع على X</h2></div></div><p>رابط منشور المشروع الذي أرسله مقدم المشروع، ولقطة المخرجات متاحة للتحميل.</p><div class="actions"><a class="button" href="{html.escape(x_post_url,quote=True)}" target="_blank" rel="noopener">عرض المنشور على X</a><a class="button light" href="files/athar-project-snapshot.png" download>تحميل صورة المخرجات</a></div><p class="muted">رابط المنشور مسجل أيضًا في ملف حقول التقديم داخل الحزمة. يراجع مقدم المشروع الإقرار ويختاره بنفسه.</p></section>'''
        else:
            post_section=f'''<section id="post" class="post"><div class="section-head"><div><span class="eyebrow">خطوة التقديم من حسابكم</span><h2>نص منشور X وصورة المخرجات</h2></div></div><blockquote>{html.escape(post)}</blockquote><div class="actions"><a class="button" href="{html.escape(intent)}" target="_blank" rel="noopener">فتح مسودة على X</a><a class="button light" href="files/athar-project-snapshot.png" download>تحميل الصورة وإرفاقها</a></div><p class="muted">المسودة لا تنشر تلقائيًا. أرفق الصورة، ثم انشر من الحساب الصحيح وانسخ رابط المنشور الفعلي إلى نموذج المسابقة. يراجع مقدم المشروع الإقرار ويختاره بنفسه.</p></section>'''
        brief="تحليل مستقل لفريق أثر على بيانات منح حقيقية لجهة غير ربحية؛ تقرير عربي وكود Python وبيانات منظفة وسجل تحقق وAI."
        body=f'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>أثر | بوصلة تمويل الإعاقة</title><meta name="description" content="{brief}">
<meta property="og:title" content="أثر | بوصلة تمويل الإعاقة"><meta property="og:description" content="{brief}">
<meta property="og:image" content="{url.rstrip('/')}/files/athar-project-snapshot.png"><meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="style.css"></head>
<body><a class="skip" href="#downloads">انتقل إلى الملفات</a><header><a class="brand" href="#">أثر<span>ATHAR</span></a><nav aria-label="روابط المشروع"><a href="#outputs">المخرجات</a><a href="#downloads">ملفات المشروع</a><a href="#post">منشور X</a></nav><span class="date">30 أكتوبر 2026</span></header>
<main><section class="hero"><div class="eyebrow">مجلد مشروع تحليل بيانات القطاع غير الربحي</div><h1>بوصلة تمويل<br><em>الإعاقة</em></h1><p class="lead">بيانات واضحة. مقارنة صحيحة. قرار تمويلي قابل للمراجعة.</p><p class="intro">نراجع توزيع منح خدمات الإعاقة، ونفصل البرامج والفترات قبل المقارنة، ونختبر سيناريوهات توزيع تحافظ على الميزانية. كل حساب ورسم في التقرير قابل لإعادة الإنتاج باستخدام Python.</p><div class="actions"><a class="button" href="files/athar-project-final.zip" download>تحميل مجلد المشروع كاملًا <b>ZIP</b></a><a class="button light" href="files/athar-executive-report-ar.pdf" target="_blank" rel="noopener">قراءة التقرير العربي <b>PDF</b></a></div><p class="context">دراسة مستقلة على بيانات Henry Smith Foundation في المملكة المتحدة، 2012 إلى يوليو 2025. المبالغ التزامات منح وليست أثرًا صحيًا مقاسًا.</p></section>
<section class="metrics" aria-label="نطاق التحليل"><article><strong>8,065</strong><span>منحة في المصدر الأصلي</span></article><article><strong>834</strong><span>منحة ضمن نطاق الإعاقة</span></article><article><strong>170</strong><span>منحة في برنامج المقارنة</span></article><article><strong dir="ltr">£23.85m</strong><span>التزامات مجموعة المقارنة</span></article></section>
<section class="decision"><div><span class="eyebrow">النتيجة التي تغيّر القراءة</span><h2>نفصل تركيب البرامج<br>قبل تغيير توزيع الدعم.</h2></div><div><p>في الفترة نفسها 2018–2024، تبلغ حصة South East من عدد منح الإعاقة <strong>32.4%</strong> عبر البرامج، وتصبح <strong>12.9%</strong> داخل Improving Lives. هذه مقارنة وصفية لتركيب المحفظة، ولا تثبت اختلاف الاحتياج.</p><p>القرار المقترح للجنة: اعتماد مقارنة موحدة، ومراجعة المدة والنطاق والأهلية، وجمع أدلة الاحتياج والتكلفة قبل إقرار تعديل فعلي.</p><a class="text-link" href="files/athar_submission/docs/methodology.md" download>المنهجية والافتراضات وحدود النتائج ←</a></div></section>
<section id="outputs"><div class="section-head"><div><span class="eyebrow">مخرجات التنفيذ</span><h2>لقطة المشروع</h2></div><a class="text-link" href="files/athar-project-snapshot.png" download>تحميل الصورة للنشر</a></div><a href="files/athar-project-snapshot.png" target="_blank" rel="noopener"><img class="snapshot" src="files/athar-project-snapshot.png" alt="لوحة مخرجات فريق أثر: 834 منحة في نطاق الإعاقة و170 منحة مقارنة وتوزيع المبالغ والأعداد حسب النطاق المنشور" width="1600" height="1200"></a></section>
<section class="verification"><div><strong>{check['checks_passed']}</strong><h2>فحص تحقق مستقل ناجح</h2><p>مطابقة المصدر والمنح والمجاميع والمناطق بصيغ Decimal، وحفظ الميزانية والنطاق الوطني في السيناريو، وفحص اكتمال ملفات التسليم.</p></div><a class="button light" href="files/athar_submission/outputs/validation/independent_verification.json" target="_blank" rel="noopener">عرض سجل التحقق</a></section>
<section id="downloads"><div class="section-head"><div><span class="eyebrow">المجلد النهائي</span><h2>جميع ملفات التسليم</h2></div><a class="text-link" href="files/athar-project-final.zip" download>تنزيل المجلد كاملًا</a></div><p class="muted">الأصل محفوظ، والنسخ المنظفة منفصلة. تتضمن الحزمة الكود والرسوم والتقرير وسجل التنظيف وقاموس البيانات والمنهجية وسجل AI وتعليمات التشغيل ونص العرض والتقديم.</p><a class="text-link" href="files/athar_submission/ai_usage_log.md" download>توثيق استخدام الذكاء الاصطناعي والتحقق من مخرجاته ←</a><div class="directory">{listing}</div></section>
{post_section}
</main><footer><strong>أثر | بوصلة تمويل الإعاقة</strong><p>Original grants data: Henry Smith Foundation. Registry: <a href="https://grantnav.threesixtygiving.org/datasets/" target="_blank" rel="noopener">360Giving GrantNav</a>. CC BY 4.0 as listed in the registry. Independent analysis; no endorsement or partnership implied.</p><p>التحليل والتقرير والرسوم باستخدام Python. البيانات بريطانية، ولا تمثل قياسًا للاحتياج في السعودية أو أوضاع 2026.</p></footer></body></html>'''
        css='''@font-face{font-family:Athar;src:url("files/athar_submission/assets/fonts/DejaVuSans.ttf")}@font-face{font-family:Athar;src:url("files/athar_submission/assets/fonts/DejaVuSans-Bold.ttf");font-weight:700}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:20px}body{margin:0;color:#162e42;background:#fbfcfa;font-family:Athar,system-ui,sans-serif;line-height:1.9}a{color:inherit}header,main,footer{max-width:1180px;margin:auto;padding:0 30px}header{min-height:112px;display:flex;align-items:center;gap:42px;border-bottom:1px solid #dfe8e4}.brand{text-decoration:none;font-size:40px;color:#087f82;font-weight:700;line-height:1}.brand span{display:block;font-size:9px;letter-spacing:3px;margin-top:10px}nav{display:flex;gap:28px;font-size:13px}nav a{text-decoration:none}nav a:hover,.text-link:hover{color:#087f82;text-decoration:underline}.date{margin-inline-start:auto;color:#617582;font-size:12px}.hero{padding:76px 0 54px;max-width:900px}.eyebrow{font-size:12px;letter-spacing:.1px;font-weight:700;color:#087f82}h1{font-size:66px;line-height:1.55;margin:18px 0 12px;letter-spacing:-2px}h1 em{font-style:normal;color:#087f82}h2{font-size:26px;line-height:1.8;margin:8px 0 18px}.lead{font-size:22px;font-weight:700}.intro{max-width:800px;color:#415967;font-size:16px}.actions{display:flex;gap:14px;flex-wrap:wrap;margin:30px 0 24px}.button{display:inline-flex;align-items:center;justify-content:center;gap:20px;background:#087f82;color:white;border:1px solid #087f82;padding:13px 22px;border-radius:7px;font-size:13px;font-weight:700;text-decoration:none;transition:background .15s}.button:hover{background:#05696c}.button.light{background:white;color:#162e42;border-color:#c8dad7}.button.light:hover{background:#eef5f3}.button b{font-size:10px;opacity:.8}.context,.muted{color:#617582;font-size:12px}.context{max-width:800px}.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:20px 0 56px}.metrics article{background:#edf4f1;padding:25px;border-radius:9px}.metrics strong{font-size:34px;display:block;color:#087f82;line-height:1.5}.metrics span{font-size:11px}.decision{display:grid;grid-template-columns:1fr 1.5fr;gap:70px;border-top:1px solid #dfe8e4;border-bottom:1px solid #dfe8e4;padding:48px 0}.decision p{font-size:14px;margin-top:0}.text-link{font-size:12px;color:#087f82;font-weight:700;text-decoration:none}section{margin-bottom:18px}#outputs,#downloads,.post{padding:54px 0 20px}.section-head{display:flex;align-items:center;justify-content:space-between;gap:20px}.snapshot{display:block;width:100%;height:auto;border:1px solid #deebe7;border-radius:10px;margin-top:12px}.verification{display:flex;align-items:center;justify-content:space-between;gap:40px;background:#162e42;color:white;padding:34px 40px;margin:36px 0 0;border-radius:10px}.verification strong{font-size:52px;color:#8fd2ca}.verification h2{font-size:21px;margin:0}.verification p{font-size:12px;max-width:660px;color:#c5d6dc}.directory{margin-top:26px;border-top:1px solid #dce7e2}details{border-bottom:1px solid #dce7e2}summary{cursor:pointer;padding:17px 0;font-size:14px;font-weight:700;direction:ltr}summary span{float:right;font-size:10px;color:#617582;direction:rtl}.file-list{padding:0 18px 20px}.file{display:flex;align-items:center;justify-content:space-between;gap:20px;font-size:11px;text-decoration:none;border-top:1px solid #edf1ee;padding:9px 0;direction:ltr}.file:hover{color:#087f82}.file span{overflow-wrap:anywhere}.file small{flex-shrink:0;color:#617582;font-size:10px}.post blockquote{margin:0;background:#edf4f1;padding:26px 30px;border-right:4px solid #087f82;font-size:15px;line-height:2.2;border-radius:5px}footer{border-top:1px solid #dfe8e4;padding-top:38px;padding-bottom:50px;margin-top:50px;font-size:11px;color:#617582}footer p{max-width:900px}footer strong{color:#087f82}.skip{position:absolute;top:-90px;right:20px;background:#162e42;color:white;padding:12px}.skip:focus{top:12px}a:focus-visible,summary:focus-visible{outline:3px solid #d6a84b;outline-offset:4px}@media(max-width:750px){header,main,footer{padding-left:20px;padding-right:20px}header{min-height:95px;gap:20px}nav{gap:14px;font-size:10px}.date{display:none}.brand{font-size:32px}.hero{padding-top:48px}h1{font-size:44px}.lead{font-size:17px}.intro{font-size:14px}.metrics{grid-template-columns:repeat(2,1fr);gap:12px;padding-bottom:35px}.metrics strong{font-size:28px}.metrics article{padding:20px}.decision{grid-template-columns:1fr;gap:10px;padding:30px 0}.verification{display:block;padding:25px}.verification .button{margin-top:14px}.section-head{align-items:flex-start;flex-direction:column;gap:0}h2{font-size:23px}.file{font-size:9px}.actions .button{width:100%}.post blockquote{font-size:13px;padding:22px}#outputs,#downloads,.post{padding-top:35px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.button{transition:none}}'''
        (dist/"index.html").write_text(body,encoding="utf-8");(dist/"style.css").write_text(css,encoding="utf-8")
        # Validate all local paths in generated HTML, including downloadable original/source files.
        from html.parser import HTMLParser
        class Links(HTMLParser):
            def handle_starttag(self,tag,attrs):
                for k,v in attrs:
                    if k in {"href","src"} and v and not v.startswith(("#","http:","https:")):
                        from urllib.parse import unquote
                        if not (dist/unquote(v)).is_file():raise FileNotFoundError(v)
        Links().feed(body)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise AssertionError("Archive CRC failed")
        archived={n.removeprefix("athar_submission/") for n in z.namelist()}
        if archived!={p.relative_to(ROOT).as_posix() for p in included}:raise AssertionError("Archive contents mismatch")
    print(json.dumps({"archive":str(archive),"bytes":archive.stat().st_size,"files":len(included),"zip_crc":"passed","local_link_check":"passed" if site else "not_requested"},ensure_ascii=False,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True);parser.add_argument("--site");parser.add_argument("--url",default="")
    a=parser.parse_args();package(a.output,a.site,a.url)
