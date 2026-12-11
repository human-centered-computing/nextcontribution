[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextContribution

[سير العمل والخوارزمية (بالإنجليزية)](docs/WORKFLOW.md)

## الوحدة المحلية العاملة — 0.2.0-rc.1

تعمل NextContribution بشكل مستقل وداخل واجهة NextLife المشتركة نفسها المستخدمة في NextLog.
تتيح جلسة NextLife/NextID الحالية الدخول التلقائي. الإنجليزية افتراضية مع التركية والألمانية
والعربية واتجاه RTL. نُفّذت أجزاء العمل البشري والذكاء الاصطناعي، وفصل الجهد والمخرجات والمنفعة،
والمراجعة المستقلة وسجل التصحيحات والاعتراضات. تتحقق الخدمة من الهوية والصلاحيات الموقعة.
يستخدم NextDeveloper مفتاح إرسال مستقلًا. تبقى البيانات الخاصة خارج السلسلة دون نقاط للأشخاص.

[البنية](docs/ARCHITECTURE.md) · [الإصدار](docs/RELEASE-0.2.0-rc.1.md) ·
[خارطة الطريق](docs/ROADMAP.md). مرشح محلي؛ جاهزية الإنتاج والتحقق التشفيري المستقل ما زالا قيد العمل.

> تم إعداد هذا المستودع الخاص استنادًا إلى مواصفات إطار العمل. يتطلب التنفيذ والإصدار والجاهزية التشغيلية مراجعة مستقلة. وتُحفظ المواد الأصلية وسجلها في إطار العمل.
>
> [المواصفات المصدرية](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextContribution/README.ar.md) · [التخطيط والتحليل](https://github.com/human-centered-computing/nextroadmap/tree/main/NextContribution)

> **معيار التوطين:** الإنجليزية هي اللغة المرجعية والافتراضية والاحتياطية؛ والألمانية والتركية والعربية ترجمات إلزامية قابلة للاختيار. يجوز الاحتفاظ باللغات الإضافية الموجودة. راجع [سياسة HCC](https://github.com/human-centered-computing/.github/blob/main/POLICIES.md#10-multilingual-and-universal-design).

**كل جهد مرئي، وكل مساهمة محل تقدير.**

NextContribution مبادرة في NextLife لتسجيل المساهمات البشرية والتحقق منها ونسبها والاعتراف بها على نحو مناسب عبر المشاريع. صُممت لتبدأ داخل NextLife وتدعم في النهاية النشر كخدمة مستقلة.

## المستودع واعتماديات الوحدات

- **مستودع المنتج المستقل:** [NextContribution](https://github.com/human-centered-computing/nextcontribution)
- [دليل مستودعات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/README.ar.md)

**الوحدات والمستودعات المرتبطة (مراجع تصميمية وليست دليلًا على تكامل عامل):**

- [NextDeveloper](https://github.com/human-centered-computing/nextdeveloper) · [مواصفات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextDeveloper/README.ar.md)
- [NextCode](https://github.com/human-centered-computing/nextcode) · [مواصفات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextCode/README.ar.md)
- [NextAudit](https://github.com/human-centered-computing/nextaudit) · [مواصفات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextAudit/README.ar.md)
- [NextResult](https://github.com/human-centered-computing/nextresult) · [مواصفات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextResult/README.ar.md)
- [NextID](https://github.com/human-centered-computing/nextid) · [مواصفات إطار العمل](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextID/README.ar.md)

## النطاق

قد تشمل المساهمات تطوير البرمجيات والأفكار والهندسة المعمارية والبحث والعمل العلمي وتأليف الكتب والمحتوى والتصميم والترجمة والتحرير والاختبار والمراجعة. الشخص الذي يرفع ملفًا إلى GitHub أو GitLab ليس بالضرورة مؤلفه.

## الهندسة المعمارية المقترحة — لم تُنفذ بعد

- **خدمة المساهمة:** سجل مستقل عن المزود للمشاريع والأشخاص والأدوار والأدلة والمساهمات المراجعة.
- **المصادر:** GitHub وGitLab المستضاف ذاتيًا وربما أنظمة مشاريع أو مؤسسات أخرى.
- **نظام السجلات المرجعي:** قاعدة PostgreSQL مقترحة مع ضوابط الوصول وتاريخ التدقيق.
- **المراجعة:** يفحص المراجعون المخولون إعلانات المساهمة والأدلة. تتطلب التصحيحات والنزاعات قرارات قابلة للتتبع.
- **التحقق المستقبلي بسلسلة الكتل:** يمكن تثبيت تجزئات السجلات المعتمدة وطوابع زمن التحقق على سلسلة كتل. لا تكتب المحتويات السرية والبيانات الشخصية مباشرة على السلسلة.

## المبادئ

1. **الاعتراف:** يمتد العمل ذو المعنى إلى ما وراء التزامات الكود.
2. **نسب المساهمة المستند إلى الأدلة:** قد يدعم تاريخ الإصدارات النسب لكنه لا يثبت وحده التأليف المفاهيمي أو الملكية القانونية.
3. **أدوار متميزة:** يُسجل مؤسسو المشروع والمؤلفون ومسؤولو الصيانة والمساهمون اللاحقون بصورة منفصلة.
4. **الخصوصية:** لا تُنشر سجلات مساهمات المشاريع الخاصة تلقائيًا.
5. **المساءلة:** تترك التصحيحات مسارًا مفهومًا قابلًا للتدقيق.
6. **الاستقلال:** لا يعتمد نظام المساهمة على مزود استضافة كود واحد.

## خارطة الطريق الأولية

1. تحديد نموذج بيانات المساهمة وسير الإعلان والمراجعة في NextLife.
2. إنشاء نموذج أولي لتكامل GitHub وتوليد ملخصات مساهمة مراجعة.
3. المواءمة مع سجل التأليف الحالي على مستوى القصة في Human-Centered Universe.
4. إضافة تكامل GitLab محلي، وتقييم تثبيت سلامة السجلات بسلسلة الكتل لاحقًا.

## السجلات القائمة

تحتفظ NextLife بالفعل بوثائق الأصل والمساهمة الأولية في [docs/attribution](https://github.com/human-centered-computing/nextlife-framework/blob/main/docs/attribution/README.md). يستكمل NextContribution تلك السجلات بدل الكتابة فوقها بصمت.

**الحالة:** تطبيق مساهمات محلي عامل مع تكامل NextLedger اختياري؛ راجع سجل التنفيذ والقبول أعلاه.

## التكامل مع NextDeveloper

يسجل مصنع البرمجيات المساهمات البشرية والمدعومة بالذكاء الاصطناعي والمتحقق منها استقلالًا، لا سجل مساهمات منافسًا. سجّل أدلة التقنية والتصميم والمعرفة والتعاون والاستدامة والأثر الإنساني؛ ميّز نسب المساهمة عن هوية الرافع. يحق للمساهمين فحص التقييمات والطعن فيها. لا ترتيب آلي للأشخاص أو قرار وظيفي ذي تبعات استنادًا إلى القياسات عن بعد وحدها. GitHub هو محول المصدر الأول، وتُقيّم المحولات المحلية لاحقًا.
