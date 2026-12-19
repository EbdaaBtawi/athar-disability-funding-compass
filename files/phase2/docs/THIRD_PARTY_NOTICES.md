# المكونات الجاهزة والإسناد

- بيانات المنح: Henry Smith Foundation، عبر 360Giving، بترخيص CC BY 4.0. حُفظ المصدر الخام ونُظفت المسافات والتواريخ والأنواع، ثم اشتُقت المؤشرات والمجموعات. انظر source_and_license.md في المشروع الأصلي.
- Pyodide 0.27.7: مشروع Pyodide، ترخيص MPL-2.0؛ الملفات الثنائية وJavaScript وstdlib من حزمة npm الرسمية pyodide@0.27.7، دون تعديل. المصدر: https://github.com/pyodide/pyodide/tree/0.27.7 . نص الترخيص مرفق في dashboard/vendor/pyodide/LICENSE. CPython 3.12.7 وPSF license مرفقان في CPYTHON-LICENSE. لا تتضمن هذه النسخة حزم علمية اختيارية؛ المحرك التحليلي يستخدم المكتبة القياسية.
- DejaVu Sans: خط واجهة محلي؛ الترخيص المضمن في dashboard/fonts/ يحفظ إشعارات حقوق Bitstream/DejaVu. يستخدم التقرير الأصلي الخط نفسه.
- Noto Sans Arabic: خط إعداد العرض؛ من مشروع Google Noto بترخيص SIL Open Font License. الشرائح تستخدمه؛ PDF يتضمن الخطوط اللازمة للقراءة. عند تحرير PPTX على جهاز لا يتضمن الخط، ثبّت Noto Sans Arabic من مصدره الرسمي أو راجع العرض للتأكد من استبداله بصورة سليمة.
- نموذج الصوت facebook/mms-tts-ara: Vineel Pratap et al., Meta AI. CC BY-NC 4.0؛ عرض هاكاثون غير تجاري. انظر narration/ATTRIBUTION.txt وMODEL_CARD.md وmodel_provenance.json. لم نعد ترخيص النموذج؛ أوزانه غير مضمنة. https://huggingface.co/facebook/mms-tts-ara
- أدوات إنتاج الملفات: Artifact Tool لإنشاء عناصر العرض، LibreOffice لإخراج PDF، FFmpeg لإنتاج MP4، ReportLab/Pillow لتجميع الملخص والوسائط. لا يُعاد توزيع هذه الأدوات ضمن الحزمة. متطلبات التحليل الأصلي مذكورة في requirements.txt وسجله الأصلي.

هذا المشروع دراسة مستقلة، ولا يفترض اعتماد الممول أو رعايته أو إقراره للنتائج.
