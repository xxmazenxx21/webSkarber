import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# إعداد المتصفح
options = webdriver.ChromeOptions()
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def scrape_google_maps(search_query, niche_name):
    url = f"https://www.google.com/maps/search/{search_query}"
    driver.get(url)
    print(f"\n--- جاري البحث عن: {search_query} (Niche: {niche_name}) ---")
    
    wait = WebDriverWait(driver, 20)
    time.sleep(5) 

    # خطوة الـ Scrolling العنيفة
    last_height = 0
    while True:
        try:
            scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
            driver.execute_script('arguments[0].scrollTop = arguments[0].scrollHeight', scrollable_div)
            time.sleep(3) 
            new_height = driver.execute_script('return arguments[0].scrollHeight', scrollable_div)
            if new_height == last_height:
                break
            last_height = new_height
        except:
            break

    links = driver.find_elements(By.CLASS_NAME, "hfpxzc")
    urls = [link.get_attribute("href") for link in links]
    print(f"تم العثور على {len(urls)} نتيجة.")

    with open('google_maps_leads_niche.csv', mode='a', newline='', encoding='utf-8-sig') as file:
        fieldnames = ['Niche', 'Name', 'Phone', 'Address', 'Website', 'Google_Maps_URL']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if file.tell() == 0: writer.writeheader()

        for index, company_url in enumerate(urls):
            try:
                driver.get(company_url)
                time.sleep(4) 

                # سحب الاسم (أضمن طريقة)
                try:
                    name_element = wait.until(EC.presence_of_element_located((By.XPATH, '//h1')))
                    name = name_element.text
                except:
                    name = "لم يتم العثور على اسم"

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

                # سحب الويب سايت
                try:
                    website_elem = driver.find_element(By.XPATH, '//a[contains(@data-item-id, "authority")]')
                    website = website_elem.get_attribute("href")
                except: website = "غير متوفر"

                # كتابة السطر مع إضافة الـ Niche
                writer.writerow({
                    'Niche': niche_name,
                    'Name': name,
                    'Phone': phone,
                    'Address': address,
                    'Website': website,
                    'Google_Maps_URL': company_url
                })
                file.flush()
                print(f"[{index+1}/{len(urls)}] حفظ: {name} | Niche: {niche_name}")
                
            except Exception as e:
                continue

if __name__ == "__main__":
    # قائمة الكلمات والـ Niche المرتبط بكل واحدة
    search_queries = [
        {"query": "محلات قهوة في الرياض", "niche": "قهوة"},
        {"query": "مناحل عسل في السعودية", "niche": "عسل"},
        {"query": "شركات استيراد بن في جدة", "niche": "بن"}
    ]
    
    try:
        for item in search_queries:
            scrape_google_maps(item["query"], item["niche"])
    finally:
        driver.quit()
        print("\n✅ المهمة انتهت! افحص ملف google_maps_leads_niche.csv")