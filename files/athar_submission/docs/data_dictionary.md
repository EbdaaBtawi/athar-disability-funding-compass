# قاموس البيانات

وحدة كل صف: منحة ممنوحة. المعرف الفريد: grant_id. قد تتكرر المؤسسة في منح متعددة. اللغة والوصف والتصنيف كما نشرها المصدر بعد تطبيع المسافات فقط.

| الاسم المنظف | حقل المصدر | التعريف والوحدة |
|---|---|---|
| grant_id | Identifier | معرف المنحة الفريد، نص |
| source_grant_id | Grant ID | المعرف الداخلي لدى الممول، نص |
| title | Title | عنوان المنحة المنشور |
| description | Description | وصف الغرض كما نشره الممول، ليس نتيجة مقاسة |
| currency | Currency | جميع السجلات GBP |
| amount_applied_gbp | Amount Applied For | مبلغ الطلب المنشور بالجنيه؛ الفراغ غير معروف |
| amount_awarded_gbp | Amount Awarded | مبلغ التزام المنحة بالجنيه، وليس إنفاقًا سنويًا |
| award_date | Award Date | تاريخ منح التمويل ISO YYYY-MM-DD |
| duration_months | Planned Dates:Duration (months) | مدة مخططة؛ الصفر يحتفظ به ولا يقسم عليه |
| recipient_name | Recipient Org:Name | اسم المؤسسة المتلقية |
| charity_number | Recipient Org:Charity Number | رقم جمعية منشور، قد لا ينطبق أو لا ينشر |
| company_number | Recipient Org:Company Number | رقم شركة منشور، ليس شرطًا لجميع المؤسسات |
| recipient_id | Recipient Org:Identifier | معرف الجهة المستقر المستخدم للتجميع |
| postal_code | Recipient Org:Postal Code | رمز بريدي مؤسسي؛ لا نشتق منه نطاق المستفيدين |
| classification | Classifications:Title | تصنيف الممول؛ النطاق المحدد Disability أو Learning Disabilities فقط |
| beneficiary_region | Beneficiary Location:Name | نطاق المستفيدين كما في المصدر؛ قد يكون وطنيًا |
| funder_id | Funding Org:Identifier | معرف الممول |
| funder_name | Funding Org:Name | اسم الممول |
| programme | Grant Programme:Title | برنامج المنحة، أساس فصل المقارنات |
| last_modified | Last modified | تاريخ تحديث المصدر، ليس تاريخ صرف الأموال |
| data_source | Data Source | رابط الناشر |
| organisation_reference | Organisation Reference | مرجع إضافي للجهة لدى الممول |

## الأعمدة المشتقة

| العمود | القاعدة |
|---|---|
| award_year | سنة award_date |
| is_disability_scope | مطابقة تصنيفي المصدر المحددين دون تشخيص من النص |
| is_supplement | برنامج National Insurance Uplift |
| is_national_scope | National أو UK wide or more than one Nation |
| request_amount_published | يوجد مبلغ طلب منشور |
| award_exceeds_published_request | المبلغ الممنوح أكبر من مبلغ الطلب المنشور؛ وسم مراجعة لا حكم خطأ |
| positive_duration | المدة أكبر من الصفر |
| planned_commitment_per_month_gbp | الالتزام ÷ المدة الموجبة؛ تطبيع تخطيطي وليس صرفًا شهريًا؛ غير متاح للمدة صفر |
| award_high_iqr_flag | قيمة أكبر من Q3+1.5×IQR في جميع سجلات المصدر؛ تحتفظ بالسجل |

تصنيف Learning Disabilities يظل تصنيفًا أصليًا للممول ولا يستخدم لتشخيص أفراد أو إعادة تصنيف حالات. National ليس منطقة محلية ولا يعاد توزيع قيمته ضمن المحاكاة.
