import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- إعداد المتصفح ---
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
# options.add_argument("--headless") # فك التهميش لو مش عايز المتصفح يظهر قدامك
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scrape_google_maps(city, niche_info):
    search_query = f"{niche_info['query_term']} في {city}"
    niche_name = niche_info['niche_label']
    
    url = f"https://www.google.com/maps/search/{search_query}"
    driver.get(url)
    
    # حركة الـ Zoom Out عشان يفرش نتايج أكتر (25%)
    driver.execute_script("document.body.style.zoom='25%'")
    
    print(f"\n🌍 جاري غزو منطقة: {city} | النيش: {niche_name}")
    time.sleep(5) 

    # --- الـ Super Scroll لجمع الـ 300+ رابط ---
    print(f"📡 جاري سحب الروابط... خليك صبور")
    last_count = 0
    max_retries = 5  
    retries = 0

    while True:
        try:
            # البحث عن القائمة الجانبية (role="feed")
            scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
            driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
            time.sleep(3) 
            
            current_elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
            current_count = len(current_elements)
            print(f"📡 العداد وصل لـ {current_count} مكان في {city}...", end="\r")

            if current_count == last_count:
                retries += 1
                if retries >= max_retries: break
            else:
                retries = 0 
            last_count = current_count
        except:
            break

    # سحب الروابط والأسماء من الـ aria-label (حل مشكلة الاسم)
    elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
    leads_to_visit = []
    for el in elements:
        full_label = el.get_attribute("aria-label")
        link = el.get_attribute("href")
        if full_label and link:
            clean_name = full_label.split('·')[0].strip() 
            leads_to_visit.append({"name": clean_name, "link": link})

    print(f"\n✅ تم لقط {len(leads_to_visit)} اسم بنجاح. بدأت عملية سحب التليفونات...")

    # --- الدخول لسحب البيانات التفصيلية ---
    with open('saudi_market_leads_mega.csv', mode='a', newline='', encoding='utf-8-sig') as file:
        fieldnames = ['City', 'Niche', 'Name', 'Phone', 'Address', 'Google_Maps_URL']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0: writer.writeheader()

        for index, lead in enumerate(leads_to_visit):
            try:
                driver.get(lead['link'])
                time.sleep(2) # وقت كافٍ لتحميل الرقم

                # سحب الرقم (XPath ثابت)
                try:
                    phone_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "phone:tel:")]')
                    phone_raw = phone_elem.get_attribute("data-item-id").replace("phone:tel:", "")
                    phone = f"'{phone_raw}" # علامة ' عشان الإكسيل ما يبوظش الرقم
                except: phone = "غير متوفر"

                # سحب العنوان
                try:
                    address_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "address")]')
                    address = address_elem.text.replace('\n', ' ').strip()
                except: address = "غير متوفر"

                writer.writerow({
                    'City': city, 
                    'Niche': niche_name, 
                    'Name': lead['name'], 
                    'Phone': phone, 
                    'Address': address, 
                    'Google_Maps_URL': lead['link']
                })
                file.flush()
                print(f"[{index+1}/{len(leads_to_visit)}] تم حفظ: {lead['name']}")
            except:
                continue

if __name__ == "__main__":
    # قائمة المناطق (تقسيم الرياض وجدة لمناطق بيجيب داتا أكتر بكتير)
    cities_to_scrape = ["شمال الرياض", "جنوب الرياض", "وسط جدة", "مكة المكرمة", "الدمام", "الخبر"]
    
    # النيش اللي شغالين عليه
    niche_setup = {"query_term": "عسل", "niche_label": "عسل"}
    
    try:
        for city in cities_to_scrape:
            scrape_google_maps(city, niche_setup)
    finally:
        driver.quit()
        print("\n🏆 مبروك! المهمة انتهت بنجاح. افتح ملف saudi_market_leads_mega.csv")