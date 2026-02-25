import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# إعداد المتصفح
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scrape_google_maps(city, niche_name):
    # هنا الكود بياخد الكلمة "عسل" ويضيف لها اسم المدينة أوتوماتيك
    search_query = f"{niche_name} في {city}"
    url = f"https://www.google.com/maps/search/{search_query}"
    driver.get(url)
    driver.execute_script("document.body.style.zoom='50%'")
    
    print(f"\n🌍 جاري اكتساح مدينة: {city} بحثاً عن {niche_name}...")
    time.sleep(5) 

    # --- سكرول لجمع الروابط ---
    last_count = 0
    max_retries = 5
    retries = 0
    while True:
        try:
            # محاولة الوصول للقائمة الجانبية
            scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
            driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
            time.sleep(3)
            current_count = len(driver.find_elements(By.CLASS_NAME, "hfpxzc"))
            print(f"📡 لقطنا {current_count} مكان في {city}...", end="\r")
            if current_count == last_count:
                retries += 1
                if retries >= max_retries: break
            else: retries = 0
            last_count = current_count
        except: break

    # --- سحب الأسماء والروابط من aria-label ---
    elements = driver.find_elements(By.CLASS_NAME, "hfpxzc")
    leads_to_visit = []
    for el in elements:
        try:
            full_label = el.get_attribute("aria-label")
            link = el.get_attribute("href")
            if full_label and link:
                clean_name = full_label.split('·')[0].strip()
                leads_to_visit.append({"name": clean_name, "link": link})
        except: continue

    # --- حفظ البيانات ---
    with open('KSA_Business_Leads.csv', mode='a', newline='', encoding='utf-8-sig') as file:
        fieldnames = ['City', 'Niche', 'Name', 'Phone', 'Address', 'Google_Maps_URL']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0: writer.writeheader()

        for index, lead in enumerate(leads_to_visit):
            try:
                driver.get(lead['link'])
                time.sleep(2)
                try:
                    phone_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "phone:tel:")]')
                    phone = f"'{phone_elem.get_attribute('data-item-id').replace('phone:tel:', '')}"
                except: phone = "غير متوفر"
                try:
                    address_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "address")]')
                    address = address_elem.text.replace('\n', ' ').strip()
                except: address = "غير متوفر"

                writer.writerow({'City': city, 'Niche': niche_name, 'Name': lead['name'], 'Phone': phone, 'Address': address, 'Google_Maps_URL': lead['link']})
                file.flush()
                print(f"[{index+1}/{len(leads_to_visit)}] حفظ: {lead['name']}")
            except: continue

if __name__ == "__main__":
    # --- قائمة شاملة لأهم مدن السعودية ---
    saudi_cities = [
      "محلات القاهره"
    ]
    
    # الكلمة اللي بتسيرش بيها (النيش)
    target_niche = "عسل" 

    try:
        for city in saudi_cities:
            scrape_google_maps(city, target_niche)
    finally:
        driver.quit()
        print("\n🏆 اكتمل غزو المملكة بنجاح! الداتا كلها في ملف KSA_Business_Leads.csv")