"""Lightweight message catalogue for the supported report/UI languages.

The prototype deliberately avoids a full i18n toolchain (Babel/PO files). A
plain dictionary is enough for the three languages we ship and keeps the
dependency set small. Look up ``translate(key, lang, **kwargs)``; unknown keys
or languages fall back to English so a partially translated catalogue never
breaks a page.
"""

from flask import g

DEFAULT_LANGUAGE = "en"

LANGUAGES = {
    "en": {"native": "English", "prompt": "English", "dir": "ltr"},
    "he": {"native": "עברית", "prompt": "Hebrew", "dir": "rtl"},
    "ar": {"native": "العربية", "prompt": "Arabic", "dir": "rtl"},
}

SUPPORTED_LANGUAGES = tuple(LANGUAGES)

TRANSLATIONS = {
    "en": {
        "app.name": "Ultrasound Analyzer",
        "nav.new_session": "New session",
        "footer.disclaimer": (
            "Decision-support prototype. Not a medical device. All findings "
            "require clinician review."
        ),
        "index.heading": "Exam sessions",
        "index.empty": "No sessions yet.",
        "index.create_first": "Create your first session",
        "table.patient_ref": "Patient ref",
        "table.exam_type": "Exam type",
        "table.operator": "Operator",
        "table.images": "Images",
        "table.status": "Status",
        "table.created": "Created",
        "status.signed": "Signed",
        "status.analyzed": "Analyzed",
        "status.empty": "Empty",
        "status.draft": "Draft",
        "status.signed_by": "Signed by {name}",
        "action.open": "Open",
        "action.cancel": "Cancel",
        "action.view_report": "View report",
        "action.all_sessions": "All sessions",
        "action.back_to_session": "Back to session",
        "action.printable": "Printable version",
        "action.save_changes": "Save changes",
        "action.sign_report": "Sign report",
        "action.delete_session": "Delete session",
        "action.apply": "Apply",
        "new.heading": "New exam session",
        "form.patient_ref": "Patient reference",
        "form.patient_ref_placeholder": "e.g. PT-00123 (use a de-identified ref)",
        "form.operator": "Operator",
        "form.operator_placeholder": "Clinician / sonographer name",
        "form.exam_type": "Exam type",
        "form.exam_type_placeholder": "e.g. abdominal, obstetric",
        "form.language": "Report language",
        "form.create_session": "Create session",
        "label.patient_ref": "Patient ref",
        "label.exam_type": "Exam type",
        "label.operator": "Operator",
        "label.created": "Created",
        "label.status": "Status",
        "label.language": "Language",
        "upload.heading": "Upload images or video",
        "upload.instructions": (
            "Select images, DICOM files, a .zip of images, or a video file (MP4, "
            "MOV, AVI, MKV, WEBM). PNG, JPG, TIFF, BMP, or DICOM (.dcm) for "
            "images. For video, one frame is sampled every <strong>{interval}s</strong> "
            "(up to {max} frames)."
        ),
        "upload.frame_gap": "Frame gap (s)",
        "upload.submit": "Upload & analyze",
        "analysis.heading": "Analysis summary",
        "stat.images": "images",
        "stat.keyframes": "keyframes",
        "stat.good_quality": "good quality",
        "stat.duplicates": "duplicates",
        "stat.poor_quality": "poor quality",
        "images.heading": "Images",
        "images.sharpness": "sharpness",
        "images.no_images": "No images uploaded yet.",
        "badge.keyframe": "keyframe",
        "badge.duplicate": "duplicate",
        "confirm.delete": "Delete this session and its images?",
        "report.title": "Report · Session #{id}",
        "report.page_heading": "Report — Session #{id}",
        "report.doctor_heading": "Doctor report",
        "report.generate": "Generate report with AI",
        "report.regenerate": "Regenerate with AI",
        "report.placeholder": "Generate a report from the analysis…",
        "report.source.ai": (
            "AI draft generated from the keyframe images and analysis — review "
            "and edit before signing. Keyframes are sent to the configured AI "
            "provider when generating."
        ),
        "report.source.fallback": (
            "Drafted from the quality analysis only (offline mode, no AI vision "
            "endpoint) — review and edit before signing."
        ),
        "report.source.edited": "Edited by clinician.",
        "report.source.none": (
            "No report drafted yet. Generate one from the keyframe images and "
            "analysis."
        ),
        "report.generated_at": "· {date} UTC",
        "report.signed_locked": "This report is signed and locked from further edits.",
        "report.language_label": "Report language",
        "sign.heading": "Sign off",
        "sign.instructions": (
            "By signing you confirm you have reviewed the report. This is "
            "recorded in the audit log."
        ),
        "sign.name_placeholder": "Clinician name",
        "banner.signed": "Signed by {name} on {date} UTC",
        "print.title": "Ultrasound Report — Session #{id}",
        "print.heading": "Ultrasound Report",
        "print.session": "Session",
        "print.signature": "Clinician signature",
        "print.signed": "{name} — {date} UTC",
        "print.no_report": "No report drafted.",
        "quality.good": "good",
        "quality.fair": "fair",
        "quality.poor": "poor",
        "quality.unknown": "unknown",
        "reason.blurry": "blurry",
        "reason.too_dark": "too dark",
        "reason.too_bright": "too bright",
        "reason.low_contrast": "low contrast",
        "fallback.exam_type": "unspecified ultrasound exam",
        "report.findings": "FINDINGS",
        "report.image_quality": "IMAGE QUALITY",
        "report.impression": "IMPRESSION",
        "report.recommendation": "RECOMMENDATION",
        "fallback.no_ai": (
            "Automated image interpretation was unavailable for this draft (no AI "
            "vision endpoint configured or the request failed), so no clinical "
            "findings are reported."
        ),
        "fallback.summary": (
            "A total of {total} image(s) were submitted for this {exam_type} "
            "examination. After automated quality screening, {selected} "
            "keyframe(s) were selected for review."
        ),
        "fallback.keyframes_ranked": "Selected keyframes, ranked by sharpness:",
        "fallback.keyframe_line": (
            "- {name}: sharpness {sharpness}, quality {quality}{concern}"
        ),
        "fallback.concern": "; concerns: {concerns}",
        "fallback.quality": (
            "{good} image(s) met good-quality criteria and {poor} were flagged as "
            "poor quality. {duplicates} near-duplicate image(s) were removed from "
            "the keyframe set."
        ),
        "fallback.quality_concerns": (
            "The most common quality concerns were: {concerns}."
        ),
        "fallback.impression_none": (
            "No reliable keyframes could be selected from this image set, so no "
            "image-based observations are reported."
        ),
        "fallback.impression_ok": (
            "The selected keyframes provide an image set for review. This "
            "automated assessment describes image quality only and does not "
            "constitute a diagnostic interpretation."
        ),
        "fallback.reco_retake": (
            "A qualified clinician should review the selected keyframes. Consider "
            "repeat acquisition if image quality is insufficient for the intended "
            "assessment."
        ),
        "fallback.reco_review": (
            "A qualified clinician should review the selected keyframes and "
            "confirm the findings before signing this report."
        ),
        "fallback.disclaimer": (
            "This report was generated as automated decision support and requires "
            "independent clinician review."
        ),
        "flash.session_created": "Session created. Upload a set of images to begin.",
        "flash.upload_locked": "This report is signed; uploads are locked.",
        "flash.uploaded": (
            "Uploaded, analyzed {saved} image(s), and drafted the report."
        ),
        "flash.no_valid_upload": "No valid images or video frames found in the upload.",
        "flash.report_signed": "Report signed.",
        "flash.report_already_signed": "Report is already signed.",
        "flash.generate_locked": "This report is signed and can no longer be regenerated.",
        "flash.upload_before_generate": "Upload images before generating a report.",
        "flash.ai_generated": "AI report generated. Review and edit before signing.",
        "flash.offline_drafted": (
            "Report drafted from analysis (offline mode). Review before signing."
        ),
        "flash.report_saved": "Report changes saved.",
        "flash.edit_locked": "This report is signed and can no longer be edited.",
        "flash.session_deleted": "Session deleted.",
        "flash.language_updated": "Report language updated.",
    },
    "he": {
        "app.name": "מנתח אולטרסאונד",
        "nav.new_session": "סשן חדש",
        "footer.disclaimer": (
            "אב-טיפוס לתמיכה בקבלת החלטות. אינו מכשיר רפואי. כל הממצאים מחייבים "
            "סקירה של רופא."
        ),
        "index.heading": "סשנים של בדיקות",
        "index.empty": "אין סשנים עדיין.",
        "index.create_first": "צור את הסשן הראשון שלך",
        "table.patient_ref": "מזהה מטופל",
        "table.exam_type": "סוג בדיקה",
        "table.operator": "מפעיל",
        "table.images": "תמונות",
        "table.status": "סטטוס",
        "table.created": "נוצר",
        "status.signed": "חתום",
        "status.analyzed": "נותח",
        "status.empty": "ריק",
        "status.draft": "טיוטה",
        "status.signed_by": "חתום על ידי {name}",
        "action.open": "פתח",
        "action.cancel": "ביטול",
        "action.view_report": "הצג דוח",
        "action.all_sessions": "כל הסשנים",
        "action.back_to_session": "חזרה לסשן",
        "action.printable": "גרסה להדפסה",
        "action.save_changes": "שמור שינויים",
        "action.sign_report": "חתום על הדוח",
        "action.delete_session": "מחק סשן",
        "action.apply": "החל",
        "new.heading": "סשן בדיקה חדש",
        "form.patient_ref": "מזהה מטופל",
        "form.patient_ref_placeholder": "למשל PT-00123 (השתמש במזהה אנונימי)",
        "form.operator": "מפעיל",
        "form.operator_placeholder": "שם הרופא / הסונוגרף",
        "form.exam_type": "סוג בדיקה",
        "form.exam_type_placeholder": "למשל בטן, מיילדות",
        "form.language": "שפת הדוח",
        "form.create_session": "צור סשן",
        "label.patient_ref": "מזהה מטופל",
        "label.exam_type": "סוג בדיקה",
        "label.operator": "מפעיל",
        "label.created": "נוצר",
        "label.status": "סטטוס",
        "label.language": "שפה",
        "upload.heading": "העלה תמונות או וידאו",
        "upload.instructions": (
            "בחר תמונות, קובצי DICOM, קובץ .zip של תמונות, או קובץ וידאו (MP4, MOV, "
            "AVI, MKV, WEBM). לתמונות: PNG, JPG, TIFF, BMP או DICOM (.dcm). עבור "
            "וידאו, נדגמת תמונה אחת כל <strong>{interval}ש'</strong> (עד {max} פריימים)."
        ),
        "upload.frame_gap": "מרווח פריימים (ש')",
        "upload.submit": "העלה ונתח",
        "analysis.heading": "סיכום ניתוח",
        "stat.images": "תמונות",
        "stat.keyframes": "פריימי מפתח",
        "stat.good_quality": "איכות טובה",
        "stat.duplicates": "כפילויות",
        "stat.poor_quality": "איכות ירודה",
        "images.heading": "תמונות",
        "images.sharpness": "חדות",
        "images.no_images": "לא הועלו תמונות עדיין.",
        "badge.keyframe": "פריים מפתח",
        "badge.duplicate": "כפילות",
        "confirm.delete": "למחוק את הסשן והתמונות שלו?",
        "report.title": "דוח · סשן #{id}",
        "report.page_heading": "דוח — סשן #{id}",
        "report.doctor_heading": "דוח רופא",
        "report.generate": "צור דוח עם AI",
        "report.regenerate": "צור מחדש עם AI",
        "report.placeholder": "צור דוח מהניתוח…",
        "report.source.ai": (
            "טיוטת AI שנוצרה מהפריימים והניתוח — יש לסקור ולערוך לפני חתימה. "
            "הפריימים נשלחים לספק ה-AI המוגדר בעת היצירה."
        ),
        "report.source.fallback": (
            "טיוטה מניתוח האיכות בלבד (מצב לא מקוון, ללא נקודת קצה חזותית של AI) "
            "— יש לסקור ולערוך לפני חתימה."
        ),
        "report.source.edited": "נערך על ידי הרופא.",
        "report.source.none": "טרם נוצר דוח. צור דוח מהפריימים והניתוח.",
        "report.generated_at": "· {date} UTC",
        "report.signed_locked": "הדוח חתום ונעול מפני עריכה נוספת.",
        "report.language_label": "שפת הדוח",
        "sign.heading": "חתימה",
        "sign.instructions": (
            "בחתימה אתה מאשר שסקרת את הדוח. הפעולה נרשמת ביומן הביקורת."
        ),
        "sign.name_placeholder": "שם הרופא",
        "banner.signed": "חתום על ידי {name} ב-{date} UTC",
        "print.title": "דוח אולטרסאונד — סשן #{id}",
        "print.heading": "דוח אולטרסאונד",
        "print.session": "סשן",
        "print.signature": "חתימת רופא",
        "print.signed": "{name} — {date} UTC",
        "print.no_report": "לא נוצר דוח.",
        "quality.good": "טוב",
        "quality.fair": "בינוני",
        "quality.poor": "גרוע",
        "quality.unknown": "לא ידוע",
        "reason.blurry": "מטושטש",
        "reason.too_dark": "כהה מדי",
        "reason.too_bright": "בהיר מדי",
        "reason.low_contrast": "ניגודיות נמוכה",
        "fallback.exam_type": "בדיקת אולטרסאונד לא מצוינת",
        "report.findings": "ממצאים",
        "report.image_quality": "איכות הדימות",
        "report.impression": "התרשמות",
        "report.recommendation": "המלצה",
        "fallback.no_ai": (
            "פרשנות תמונות אוטומטית לא הייתה זמינה לטיוטה זו (לא הוגדרה נקודת קצה "
            "חזותית של AI או שהבקשה נכשלה), ולכן לא מדווחים ממצאים קליניים."
        ),
        "fallback.summary": (
            "הוגשו {total} תמונות לבדיקת {exam_type} זו. לאחר סינון איכות אוטומטי, "
            "נבחרו {selected} פריימי מפתח לסקירה."
        ),
        "fallback.keyframes_ranked": "פריימי מפתח נבחרים, מדורגים לפי חדות:",
        "fallback.keyframe_line": "- {name}: חדות {sharpness}, איכות {quality}{concern}",
        "fallback.concern": "; חששות: {concerns}",
        "fallback.quality": (
            "{good} תמונות עמדו בקריטריוני איכות טובה ו-{poor} סומנו כאיכות ירודה. "
            "{duplicates} תמונות כמעט זהות הוסרו מקבוצת פריימי המפתח."
        ),
        "fallback.quality_concerns": "החששות הנפוצים ביותר לגבי איכות היו: {concerns}.",
        "fallback.impression_none": (
            "לא ניתן היה לבחור פריימי מפתח מהימנים מקבוצת התמונות הזו, ולכן לא "
            "מדווחות תצפיות מבוססות תמונה."
        ),
        "fallback.impression_ok": (
            "פריימי המפתח הנבחרים מספקים סט תמונות לסקירה. הערכה אוטומטית זו "
            "מתארת איכות תמונה בלבד ואינה מהווה פירוש אבחנתי."
        ),
        "fallback.reco_retake": (
            "רופא מוסמך צריך לסקור את פריימי המפתח הנבחרים. שקול ביצוע צילום חוזר "
            "אם איכות התמונה אינה מספקת להערכה המיועדת."
        ),
        "fallback.reco_review": (
            "רופא מוסמך צריך לסקור את פריימי המפתח הנבחרים ולאשר את הממצאים לפני "
            "חתימה על דוח זה."
        ),
        "fallback.disclaimer": (
            "דוח זה נוצר כתמיכה אוטומטית בקבלת החלטות ומחייב סקירה עצמאית של רופא."
        ),
        "flash.session_created": "הסשן נוצר. העלה סט תמונות כדי להתחיל.",
        "flash.upload_locked": "הדוח חתום; העלאות נעולות.",
        "flash.uploaded": "הועלו ונותחו {saved} תמונות, והטיוטה נוצרה.",
        "flash.no_valid_upload": "לא נמצאו תמונות או פריימי וידאו תקינים בהעלאה.",
        "flash.report_signed": "הדוח נחתם.",
        "flash.report_already_signed": "הדוח כבר חתום.",
        "flash.generate_locked": "הדוח חתום ולא ניתן ליצור אותו מחדש.",
        "flash.upload_before_generate": "העלה תמונות לפני יצירת דוח.",
        "flash.ai_generated": "דוח AI נוצר. יש לסקור ולערוך לפני חתימה.",
        "flash.offline_drafted": "הטיוטה נוצרה מהניתוח (מצב לא מקוון). יש לסקור לפני חתימה.",
        "flash.report_saved": "שינויי הדוח נשמרו.",
        "flash.edit_locked": "הדוח חתום ולא ניתן לערוך אותו יותר.",
        "flash.session_deleted": "הסשן נמחק.",
        "flash.language_updated": "שפת הדוח עודכנה.",
    },
    "ar": {
        "app.name": "محلّل الموجات فوق الصوتية",
        "nav.new_session": "جلسة جديدة",
        "footer.disclaimer": (
            "نموذج أولي لدعم القرار. ليس جهازًا طبيًا. جميع النتائج تتطلب مراجعة طبيب."
        ),
        "index.heading": "جلسات الفحص",
        "index.empty": "لا توجد جلسات بعد.",
        "index.create_first": "أنشئ جلستك الأولى",
        "table.patient_ref": "معرّف المريض",
        "table.exam_type": "نوع الفحص",
        "table.operator": "المشغّل",
        "table.images": "الصور",
        "table.status": "الحالة",
        "table.created": "أُنشئت",
        "status.signed": "موقّعة",
        "status.analyzed": "محلّلة",
        "status.empty": "فارغة",
        "status.draft": "مسودة",
        "status.signed_by": "موقّعة من {name}",
        "action.open": "فتح",
        "action.cancel": "إلغاء",
        "action.view_report": "عرض التقرير",
        "action.all_sessions": "كل الجلسات",
        "action.back_to_session": "العودة إلى الجلسة",
        "action.printable": "نسخة قابلة للطباعة",
        "action.save_changes": "حفظ التغييرات",
        "action.sign_report": "توقيع التقرير",
        "action.delete_session": "حذف الجلسة",
        "action.apply": "تطبيق",
        "new.heading": "جلسة فحص جديدة",
        "form.patient_ref": "معرّف المريض",
        "form.patient_ref_placeholder": "مثال PT-00123 (استخدم معرّفًا مجهول الهوية)",
        "form.operator": "المشغّل",
        "form.operator_placeholder": "اسم الطبيب / أخصائي التصوير",
        "form.exam_type": "نوع الفحص",
        "form.exam_type_placeholder": "مثال: بطن، نساء وولادة",
        "form.language": "لغة التقرير",
        "form.create_session": "إنشاء جلسة",
        "label.patient_ref": "معرّف المريض",
        "label.exam_type": "نوع الفحص",
        "label.operator": "المشغّل",
        "label.created": "أُنشئت",
        "label.status": "الحالة",
        "label.language": "اللغة",
        "upload.heading": "ارفع صورًا أو فيديو",
        "upload.instructions": (
            "اختر صورًا، ملفات DICOM، ملف .zip للصور، أو ملف فيديو (MP4, MOV, AVI, "
            "MKV, WEBM). للصور: PNG, JPG, TIFF, BMP أو DICOM (.dcm). للفيديو، "
            "تُؤخذ إطارًا واحدًا كل <strong>{interval} ثانية</strong> (حتى {max} إطارًا)."
        ),
        "upload.frame_gap": "الفاصل الزمني للإطارات (ث)",
        "upload.submit": "ارفع وحلّل",
        "analysis.heading": "ملخص التحليل",
        "stat.images": "صور",
        "stat.keyframes": "إطارات رئيسية",
        "stat.good_quality": "جودة جيدة",
        "stat.duplicates": "مكرّرة",
        "stat.poor_quality": "جودة ضعيفة",
        "images.heading": "الصور",
        "images.sharpness": "الحدّة",
        "images.no_images": "لم تُرفع أي صور بعد.",
        "badge.keyframe": "إطار رئيسي",
        "badge.duplicate": "مكرّرة",
        "confirm.delete": "هل تريد حذف هذه الجلسة وصورها؟",
        "report.title": "التقرير · الجلسة #{id}",
        "report.page_heading": "التقرير — الجلسة #{id}",
        "report.doctor_heading": "تقرير الطبيب",
        "report.generate": "إنشاء تقرير بالذكاء الاصطناعي",
        "report.regenerate": "إعادة الإنشاء بالذكاء الاصطناعي",
        "report.placeholder": "أنشئ تقريرًا من التحليل…",
        "report.source.ai": (
            "مسودة أنشأها الذكاء الاصطناعي من الإطارات والتحليل — راجعها وعدّلها "
            "قبل التوقيع. تُرسل الإطارات إلى مزوّد الذكاء الاصطناعي المُعد عند الإنشاء."
        ),
        "report.source.fallback": (
            "مسودة من تحليل الجودة فقط (وضع غير متصل، دون نقطة نهاية رؤية للذكاء "
            "الاصطناعي) — راجعها وعدّلها قبل التوقيع."
        ),
        "report.source.edited": "عُدّلت بواسطة الطبيب.",
        "report.source.none": "لم تُنشأ مسودة بعد. أنشئ واحدة من الإطارات والتحليل.",
        "report.generated_at": "· {date} UTC",
        "report.signed_locked": "التقرير موقّع ومقفل أمام أي تعديل إضافي.",
        "report.language_label": "لغة التقرير",
        "sign.heading": "التوقيع",
        "sign.instructions": (
            "بالتوقيع أنت تؤكد أنك راجعت التقرير. يُسجَّل ذلك في سجل التدقيق."
        ),
        "sign.name_placeholder": "اسم الطبيب",
        "banner.signed": "موقّعة من {name} في {date} UTC",
        "print.title": "تقرير الموجات فوق الصوتية — الجلسة #{id}",
        "print.heading": "تقرير الموجات فوق الصوتية",
        "print.session": "الجلسة",
        "print.signature": "توقيع الطبيب",
        "print.signed": "{name} — {date} UTC",
        "print.no_report": "لم تُنشأ أي مسودة تقرير.",
        "quality.good": "جيدة",
        "quality.fair": "مقبولة",
        "quality.poor": "ضعيفة",
        "quality.unknown": "غير معروفة",
        "reason.blurry": "ضبابية",
        "reason.too_dark": "داكنة جدًا",
        "reason.too_bright": "فاتحة جدًا",
        "reason.low_contrast": "تباين منخفض",
        "fallback.exam_type": "فحص موجات فوق صوتية غير محدد",
        "report.findings": "النتائج",
        "report.image_quality": "جودة الصورة",
        "report.impression": "الانطباع",
        "report.recommendation": "التوصية",
        "fallback.no_ai": (
            "لم يتوفر التفسير الآلي للصور لهذه المسودة (لم تُعد نقطة نهاية رؤية "
            "للذكاء الاصطناعي أو فشل الطلب)، لذلك لا تُذكر أي نتائج سريرية."
        ),
        "fallback.summary": (
            "تم تقديم {total} صورة لهذا الفحص ({exam_type}). بعد الفرز الآلي "
            "للجودة، تم اختيار {selected} إطارًا رئيسيًا للمراجعة."
        ),
        "fallback.keyframes_ranked": "الإطارات الرئيسية المختارة، مرتبة حسب الحدّة:",
        "fallback.keyframe_line": "- {name}: الحدّة {sharpness}, الجودة {quality}{concern}",
        "fallback.concern": "; ملاحظات: {concerns}",
        "fallback.quality": (
            "{good} صورة استوفت معايير الجودة الجيدة و{poor} صُنّفت جودة ضعيفة. "
            "أُزيلت {duplicates} صورة شبه مكرّرة من مجموعة الإطارات الرئيسية."
        ),
        "fallback.quality_concerns": "كانت أكثر ملاحظات الجودة شيوعًا: {concerns}.",
        "fallback.impression_none": (
            "تعذّر اختيار إطارات رئيسية موثوقة من مجموعة الصور هذه، لذلك لا تُذكر "
            "أي ملاحظات قائمة على الصورة."
        ),
        "fallback.impression_ok": (
            "توفّر الإطارات الرئيسية المختارة مجموعة صور للمراجعة. يصف هذا التقييم "
            "الآلي جودة الصورة فقط ولا يشكّل تفسيرًا تشخيصيًا."
        ),
        "fallback.reco_retake": (
            "ينبغي لطبيب مؤهّل مراجعة الإطارات الرئيسية المختارة. فكّر في إعادة "
            "الالتقاط إذا كانت جودة الصورة غير كافية للتقييم المقصود."
        ),
        "fallback.reco_review": (
            "ينبغي لطبيب مؤهّل مراجعة الإطارات الرئيسية المختارة وتأكيد النتائج "
            "قبل توقيع هذا التقرير."
        ),
        "fallback.disclaimer": (
            "أُنشئ هذا التقرير كدعم آلي للقرار ويتطلب مراجعة مستقلة من طبيب."
        ),
        "flash.session_created": "أُنشئت الجلسة. ارفع مجموعة صور للبدء.",
        "flash.upload_locked": "التقرير موقّع؛ الرفع مقفل.",
        "flash.uploaded": "تم رفع وتحليل {saved} صورة وإنشاء المسودة.",
        "flash.no_valid_upload": "لم يتم العثور على صور أو إطارات فيديو صالحة.",
        "flash.report_signed": "تم توقيع التقرير.",
        "flash.report_already_signed": "التقرير موقّع بالفعل.",
        "flash.generate_locked": "التقرير موقّع ولا يمكن إعادة إنشائه.",
        "flash.upload_before_generate": "ارفع صورًا قبل إنشاء التقرير.",
        "flash.ai_generated": "أُنشئ تقرير الذكاء الاصطناعي. راجعه وعدّله قبل التوقيع.",
        "flash.offline_drafted": (
            "أُنشئت المسودة من التحليل (وضع غير متصل). راجعها قبل التوقيع."
        ),
        "flash.report_saved": "تم حفظ تغييرات التقرير.",
        "flash.edit_locked": "التقرير موقّع ولا يمكن تعديله بعد الآن.",
        "flash.session_deleted": "تم حذف الجلسة.",
        "flash.language_updated": "تم تحديث لغة التقرير.",
    },
}


def normalize_language(code):
    code = (code or "").strip().lower()
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


def current_language():
    return normalize_language(getattr(g, "lang", None))


def text_direction(lang=None):
    return LANGUAGES[normalize_language(lang or current_language())]["dir"]


def language_prompt_name(lang=None):
    return LANGUAGES[normalize_language(lang or current_language())]["prompt"]


def translate(key, lang=None, **kwargs):
    """Return ``key`` translated for ``lang`` (defaults to the request language)."""
    lang = normalize_language(lang or current_language())
    text = TRANSLATIONS.get(lang, {}).get(key)
    if text is None:
        text = TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass
    return text
