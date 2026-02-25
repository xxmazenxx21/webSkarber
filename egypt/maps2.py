import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scrape_google_maps(city, niche_name):
    search_query = f"{niche_name} في {city}"
    url = f"https://www.google.com/maps/search/{search_query}"
    driver.get(url)
    
    driver.execute_script("document.body.style.zoom='25%'")
    print(f"\n🚀 جاري البحث في {city}...")
    time.sleep(5) 

    # --- سكرول لجمع البيانات ---
    last_count = 0
    for i in range(20): 
        try:
            scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
            driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
            time.sleep(2)
            current_elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
            if len(current_elements) == last_count: break
            last_count = len(current_elements)
            print(f"📡 جمعنا {last_count} مكان حتى الآن...", end="\r")
        except: break

    # --- سحب الداتا بناءً على الـ Inspect بتاعك ---
    elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
    
    # هنخزن الداتا اللي في القائمة الأول عشان الاسم ميضيعش
    leads_to_visit = []
    for el in elements:
        full_label = el.get_attribute("aria-label") # ده اللي فيه "Sheddi Wild Honey"
        link = el.get_attribute("href")
        if full_label and link:
            # تنظيف الاسم (جوجل بتحط كلام زيادة بعد الاسم ساعات)
            clean_name = full_label.split('·')[0].strip() 
            leads_to_visit.append({"name": clean_name, "link": link})

    print(f"\n✅ تم لقط {len(leads_to_visit)} اسم بنجاح. جاري سحب الأرقام الآن...")

    # --- الدخول لسحب التليفون والعنوان ---
    with open('saudi_market_final.csv', mode='a', newline='', encoding='utf-8-sig') as file:
        fieldnames = ['City', 'Niche', 'Name', 'Phone', 'Address', 'Google_Maps_URL']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0: writer.writeheader()

        for index, lead in enumerate(leads_to_visit):
            try:
                driver.get(lead['link'])
                time.sleep(2.5) # وقت كافٍ لظهور الرقم

                # سحب الرقم
                try:
                    phone_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "phone:tel:")]')
                    phone = f"'{phone_elem.get_attribute('data-item-id').replace('phone:tel:', '')}"
                except: phone = "غير متوفر"

                # سحب العنوان
                try:
                    address_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "address")]')
                    address = address_elem.text.replace('\n', ' ').strip()
                except: address = "غير متوفر"

                writer.writerow({
                    'City': city, 'Niche': niche_name, 'Name': lead['name'], 
                    'Phone': phone, 'Address': address, 
                    'Google_Maps_URL': lead['link']
                })
                file.flush()
                print(f"[{index+1}/{len(leads_to_visit)}] تم حفظ: {lead['name']}")
            except: continue

if __name__ == "__main__":
    cities = ["الرياض", "جدة", "الدمام"] # تقدر تزود براحتك
    target_niche = "عسل" # جرب على العسل عشان الـ Inspect بتاعك كان عسل
    
    try:
        for city in cities:
            scrape_google_maps(city, target_niche)
    finally:
        driver.quit()