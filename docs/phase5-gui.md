# AmanAI Phase 5 local review

From the repository root, use the Python environment with the project requirements installed.

```sh
python -m src.phase5.gui
```

Open [the local review interface](http://127.0.0.1:8765). The server keeps one review in memory. Tabs connected to the same server share that review. **Replace text** opens a manual review of local text.

After pasting, click **Analyze document** to run local E15 detection. If the optional local GLiNER model is unavailable, E15 uses its CPU fallback. The interface reports whether analysis found matches or detection was unavailable. Analyze adds editable spans and keeps any existing spans. When the preview has zero replacements, it displays **Original text — no masking applied**.

Full and Complaint mask every annotated span. Financial retains valid currency amounts annotated with financial labels. **Compare financial extraction** runs the existing evaluator on the original and current preview. **Download protected text** downloads the approved preview as UTF-8 plain text. Changes to the review clear approval.

## سيناريو العرض

1. اضغط **Load fictional demo**. تظهر الوثيقة الخيالية وتنبؤات E15 المخزّنة مؤقتًا. لاحظ أن رقم البطاقة ظاهر في المعاينة.
2. ظلّل الرقم `2843  2674  7435  2337` كاملًا في النص الأصلي، بما في ذلك المسافات الداخلية. اختر `CARD_NUMBER` واضغط **Add selection**. تأكّد من ظهور `[CARD_1]` مكانه في المعاينة.
3. راجع النص الأصلي كاملًا والمعاينة. فعّل مربع التأكيد واضغط **Approve preview** ثم **Download protected text**. افتح الملف وتحقّق من إخفاء رقم البطاقة. بدّل السياسة ولاحظ تعطّل التنزيل إلى أن تعتمد المعاينة مجددًا.
4. لاختبار العربية والمبالغ، اضغط **Replace text** وأدخل هذا النص الخيالي:

   ```text
   👩‍💻 اسم العميل: آمال. ثم أكدت آمال أن راتبها 45000 DZD. Solde : 9000 DA.
   ```

5. أضف موضعي «آمال» بنوع `PERSON`، وحدّد صفّيهما واضغط **Link confirmed repeats**. تأكّد من استخدام الرمز نفسه في الموضعين. أضف المبلغين بنوع `BALANCE`.
6. اختر **Full** ثم اضغط **Compare financial extraction**. ستظهر القيمتان في نتائج النص الأصلي وتختفيان من نتائج المعاينة. اختر **Financial** وأعد المقارنة. ستبقى القيمتان متاحتين للاستخراج فيما يبقى الاسم محجوبًا.

## شكوى بريدية خيالية لاختبار التحليل

```text
📮 شكوى إلى بريد الجزائر
الاسم: أمينة بن سالم
العنوان: 12 شارع الياسمين، الجزائر
الهاتف: 0550 12 34 56
حسابي البريدي CCP: 12345678 مفتاح 42
رقم بطاقة الذهبية: 1234 5678 9012 3456
أرجو مراجعة الخصم.
```

ألصق النص عبر **Replace text** واختر **Full**. اضغط **Analyze document** وراجع الاسم والعنوان والهاتف والحساب البريدي مع مفتاحه ورقم البطاقة في جدول المقاطع. لاختبار التحديد اليدوي، أعد لصق النص، ثم ظلّل مجموعات رقم البطاقة الأربع واختر `CARD_NUMBER` واضغط **Add selection**. تأكّد من ظهور `[CARD_1]` ومطابقة بقية المعاينة للنص الأصلي.
