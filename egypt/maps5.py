import csv
import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# --- إعداد المتصفح بأقصى حماية من الحظر ---
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scrape_google_maps(area_query):
    # الدخول للرابط المباشر
    url = f"https://www.google.com/maps/search/{area_query}"
    driver.get(url)
    driver.execute_script("document.body.style.zoom='50%'")
    
    print(f"\n🚀 جاري الهجوم على منطقة: {area_query}")
    time.sleep(random.uniform(5, 8)) 

    # --- سكرول متطور (Super Scroll) ---
    last_count = 0
    max_retries = 8 
    retries = 0
    while True:
        try:
            # بنحاول نوصل للقائمة الجانبية اللي فيها النتائج
            scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
            driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
            time.sleep(random.uniform(2.5, 4)) # وقت للتحميل
            
            current_elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
            current_count = len(current_elements)
            print(f"📡 لقطنا {current_count} محل في {area_query}...", end="\r")
            
            if current_count == last_count:
                retries += 1
                if retries >= max_retries: break
            else:
                retries = 0
            last_count = current_count
        except: break

    # --- تخزين الروابط والأسماء قبل الدخول لسحب الأرقام ---
    elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
    leads_to_visit = []
    for el in elements:
        try:
            name = el.get_attribute("aria-label").split('·')[0].strip()
            link = el.get_attribute("href")
            if link:
                leads_to_visit.append({"name": name, "link": link})
        except: continue

    print(f"\n✅ لقطنا {len(leads_to_visit)} مكان. جاري استخراج الأرقام دلوقت...")

    # --- حفظ البيانات في ملف CSV ---
    with open('Egypt_Leads_Full.csv', mode='a', newline='', encoding='utf-8-sig') as file:
        fieldnames = ['Area', 'Store_Name', 'Phone', 'Google_Maps_URL']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0: writer.writeheader()

        for index, lead in enumerate(leads_to_visit):
            try:
                driver.get(lead['link'])
                time.sleep(random.uniform(2, 3.5)) # انتظار تحميل التفاصيل
                
                # سحب الرقم (XPath)
                try:
                    phone_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "phone:tel:")]')
                    phone = f"'{phone_elem.get_attribute('data-item-id').replace('phone:tel:', '')}"
                except: phone = "غير متوفر"

                writer.writerow({
                    'Area': area_query,
                    'Store_Name': lead['name'], 
                    'Phone': phone, 
                    'Google_Maps_URL': lead['link']
                })
                file.flush()
                print(f"[{index+1}/{len(leads_to_visit)}] حفظ: {lead['name']} | {phone}")
            except: continue

if __name__ == "__main__":
    # --- قائمة المناطق الشاملة (بدون تكرار) ---
    cairo_mega_list = [
        "محلات القاهرة",         # الطلب الأساسي في الأول
        "محلات الزمالك",         # منطقة الـ Premium
        "محلات جاردن سيتي",
        "محلات المنيل",
        "محلات مدينة نصر",
        "محلات مصر الجديدة",
        "محلات المهندسين",
        "محلات الدقي",
        "محلات التجمع الخامس",
        "محلات المعادي",
        "محلات الشيخ زايد",
        "محلات مدينة 6 أكتوبر",
        "محلات وسط البلد القاهرة",
        "محلات العتبة والموسكي",
        "محلات شبرا مصر",
        "محلات الهرم",
        "محلات فيصل",
        "محلات حلوان",
        "محلات المطرية",
        "محلات عين شمس",
        "محلات الزيتون",
        "محلات الفسطاط"
    ]
    
    try:
        for area in cairo_mega_list:
            scrape_google_maps(area)
            # استراحة بين منطقة والتانية عشان جوجل ميبلوكش الـ IP
            print(f"☕ استراحة محارب 20 ثانية قبل المنطقة اللي بعدها...")
            time.sleep(20)
    finally:
        driver.quit()
        print("\n🏆 القاهرة والجيزة بقوا معاك في شيت واحد! الملف: Egypt_Leads_Full.csv")