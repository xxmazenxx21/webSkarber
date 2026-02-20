from playwright.sync_api import sync_playwright
import pandas as pd
import time

# قائمة الكلمات البحثية
SEARCH_TERMS = [
    # الكلمات العامة
    "عسل", "العسل", "مناحل", "منحل", "المناحل", 
    "نحال", "نحالين", "النحال", "النحالين",
    
    # أنواع العسل المشهورة في السعودية (مستهدفة جداً)
    "عسل سدر", "عسل السدر", "عسل طلح", "عسل الطلح", 
    "عسل سمرة", "عسل سمره", "عسل السمرة", "عسل السمره",
    "عسل مجرى", "عسل المجرى", "عسل شوكة", "عسل شوكه",
    "عسل قتاد", "عسل سدر كشميري", "عسل مانوكا", "عسل المانوكا",
    
    # منتجات النحل والوصف
    "غذاء ملكات", "غذاء الملكات", "حبوب لقاح", "حبوب اللقاح", 
    "عكبر", "بروبوليس", "شمع عسل", "شمع العسل",
    "عسل طبيعي", "عسل بري", "عسل الغابة", "عسل الغابه",
    
    # أسماء بيزنس مشهورة في المجال
    "بيت العسل", "عالم العسل", "شهد", "الشهد", "ريق النحل", "رحيق"
]
URL = "https://eauthenticate.saudibusiness.gov.sa/inquiry"

results = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    
    for term in SEARCH_TERMS:
        print(f"\n🔎 جاري البحث عن كلمة: {term}")
        
        page = browser.new_page()
        page.goto(URL, timeout=60000)
        page.wait_for_load_state("networkidle")

        try:
            # 1. اختيار "اسم المتجر"
            page.locator("span.searchInput", has_text="اسم المتجر").click()
            page.wait_for_selector("span.searchInput.selected", timeout=10000)

            # 2. إدخال الكلمة والبحث
            page.fill("#storeName", term)
            page.locator("button", has_text="بحث").click()

            # 3. انتظار ظهور الجدول
            page.wait_for_selector("table tbody tr", timeout=20000)
            rows_count = page.locator("table tbody tr").count()
            print(f"✅ تم العثور على {rows_count} نتيجة")

            for i in range(rows_count):
                try:
                    # إعادة المسار لكل سجل لضمان استقرار SPA
                    page.goto(URL, timeout=60000)
                    page.wait_for_load_state("networkidle")
                    page.locator("span.searchInput", has_text="اسم المتجر").click()
                    page.fill("#storeName", term)
                    page.locator("button", has_text="بحث").click()
                    page.wait_for_selector("table tbody tr")

                    # تحديد الصف الحالي
                    row = page.locator("table tbody tr").nth(i)

                    # --- تعديل الترتيب بناءً على ملاحظتك ---
                    # بنبدل الـ nth عشان الاسم يروح لخانة الاسم والإنجليزي يروح لخانة الإنجليزي
                    owner_name = row.locator("td").nth(1).inner_text().strip()  # سحب الاسم
                    store_ar   = row.locator("td").nth(2).inner_text().strip()  # سحب المتجر عربي
                    store_en   = row.locator("td").nth(3).inner_text().strip()  # سحب المتجر إنجليزي

                    print(f"➡️ سجل {i+1}: {store_ar}")

                    # الضغط على زر "عرض"
                    row.locator("div.details-button", has_text="عرض").click()

                    # استخراج رقم التواصل
                    try:
                        page.wait_for_selector("text=رقم التواصل", timeout=10000)
                        phone = page.locator("text=رقم التواصل").locator("xpath=following::*[1]").inner_text().strip()
                    except:
                        phone = "غير متوفر"

                    # ترتيب الإضافة للـ List عشان يطابق رؤوس الأعمدة في الإكسيل
                    results.append([owner_name, store_ar, store_en, phone])
                    print(f"   📞 الرقم: {phone}")

                except Exception as e:
                    print(f"⚠️ خطأ في السجل رقم {i+1}")
                    continue

        except Exception as e:
            print(f"❌ خطأ في البحث عن {term}")
        
        page.close()

    browser.close()

# حفظ البيانات - التأكد من مطابقة الـ Columns لترتيب الـ results.append
df = pd.DataFrame(results, columns=["الاسم", "اسم المتجر بالعربي", "اسم المتجر بالإنجليزي", "رقم التواصل"])
df.to_excel("saudi_business_final_fixed.xlsx", index=False)

print("\n✨ تم التصليح بنجاح!")
print("📁 الملف النهائي المظبوط: saudi_business_final_fixed.xlsx")