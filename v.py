import asyncio
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from playwright.async_api import async_playwright
import os
from datetime import datetime

# Excel file configuration
EXCEL_FILE = "companies_data.xlsx"

def create_excel_file():
    """Create Excel file with headers if it doesn't exist"""
    if not os.path.exists(EXCEL_FILE):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Companies"
        
        # Add headers
        headers = ["Company Name", "Phone", "URL", "Scraped Date"]
        ws.append(headers)
        
        # Style headers
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Set column widths
        ws.column_dimensions['A'].width = 40
        ws.column_dimensions['B'].width = 20
        ws.column_dimensions['C'].width = 50
        ws.column_dimensions['D'].width = 15
        
        wb.save(EXCEL_FILE)
        print(f"✅ Created Excel file: {EXCEL_FILE}")

def get_existing_urls():
    """Get list of already scraped URLs to avoid duplicates"""
    if not os.path.exists(EXCEL_FILE):
        return set()
    
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb.active
    urls = set()
    
    for row in ws.iter_rows(min_row=2, max_col=3, values_only=True):
        if row[2]:  # If URL exists
            urls.add(row[2])
    
    wb.close()
    return urls

def add_to_excel(company_name, phone, url):
    """Add data to Excel file"""
    wb = openpyxl.load_workbook(EXCEL_FILE)
    ws = wb.active
    
    # Check if URL already exists
    for row in ws.iter_rows(min_row=2, max_col=3, values_only=True):
        if row[2] == url:
            print(f"⏭️  Already scraped: {company_name}")
            wb.close()
            return False
    
    # Add new row
    scraped_date = datetime.now().strftime("%Y-%m-%d")
    ws.append([company_name, phone, url, scraped_date])
    wb.save(EXCEL_FILE)
    wb.close()
    
    print(f"✅ Added: {company_name} | {phone}")
    return True

async def scrape_contact_from_page(page, url):
    """Extract contact information from company detail page"""
    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(2000)  # Wait for page to fully load
        
        # Extract phone number
        phone = ""
        try:
            phone_element = await page.query_selector('a[href^="tel:"]')
            if phone_element:
                phone = await phone_element.text_content()
                phone = phone.strip()
        except:
            pass
        
        return phone
    except Exception as e:
        print(f"⚠️  Error scraping contact: {str(e)}")
        return ""

async def scrape_cards(page):
    """Extract company cards from search results"""
    cards = []
    try:
        # Wait for results section
        await page.wait_for_selector('#results', timeout=15000)
        await page.wait_for_timeout(1000)
        
        # Get all company card links
        card_links = await page.query_selector_all('a[href*="/stores/"]')
        
        for link in card_links:
            try:
                # Get company name
                name_element = await link.query_selector('h3.text-base.font-extrabold')
                company_name = await name_element.text_content() if name_element else "Unknown"
                company_name = company_name.strip()
                
                # Get company URL
                company_url = await link.get_attribute('href')
                
                if company_name and company_url:
                    cards.append({
                        'name': company_name,
                        'url': company_url
                    })
            except Exception as e:
                print(f"⚠️  Error extracting card: {str(e)}")
                continue
        
        return cards
    except Exception as e:
        print(f"⚠️  Error scraping cards: {str(e)}")
        return []

async def check_next_page(page):
    """Check if there's a next page and return the link"""
    try:
        next_button = await page.query_selector('a[rel="next"]')
        if next_button:
            return await next_button.get_attribute('href')
    except:
        pass
    return None

async def main():
    search_query = input("🔍 Enter search term (e.g., قهوة, عسل): ").strip()
    
    if not search_query:
        search_query = "قهوة"  # Default to coffee
    
    print(f"\n🚀 Starting scraper for: {search_query}")
    print(f"📁 Excel file: {EXCEL_FILE}\n")
    
    # Create or load Excel file
    create_excel_file()
    existing_urls = get_existing_urls()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            # Go to main stores page
            print(f"📍 Opening: https://vision.net.sa/stores")
            await page.goto("https://vision.net.sa/stores", wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(1000)
            
            # Find and fill the search input
            print(f"🔍 Typing search term: {search_query}")
            search_input = await page.query_selector('input[name="q"]')
            if search_input:
                await search_input.fill(search_query)
                await page.wait_for_timeout(500)
            
            # Click the search button
            print("🔎 Clicking search button...")
            search_button = await page.query_selector('button:has-text("بحث الآن")')
            if not search_button:
                # Try alternative selector
                buttons = await page.query_selector_all('button')
                for btn in buttons:
                    text = await btn.text_content()
                    if "بحث" in text:
                        search_button = btn
                        break
            
            if search_button:
                await search_button.click()
            
            await page.wait_for_timeout(2000)
            
            # Get the search URL after search is done
            search_url = page.url
            
            page_number = 1
            total_scraped = 0
            
            while True:
                print(f"\n📄 Scraping Page {page_number}...")
                
                # Scrape cards from current page
                cards = await scrape_cards(page)
                
                if not cards:
                    print("❌ No cards found on this page")
                    break
                
                print(f"Found {len(cards)} companies on this page")
                
                # Process each card
                for idx, card in enumerate(cards, 1):
                    card_url = card['url']
                    
                    # Skip if already scraped
                    if card_url in existing_urls:
                        print(f"⏭️  [{idx}/{len(cards)}] Skipping (already scraped): {card['name']}")
                        continue
                    
                    print(f"\n🔗 [{idx}/{len(cards)}] Visiting: {card['name']}")
                    
                    # Scrape contact information
                    phone = await scrape_contact_from_page(page, card_url)
                    
                    # Add to Excel
                    if add_to_excel(card['name'], phone, card_url):
                        existing_urls.add(card_url)
                        total_scraped += 1
                    
                    # Go back to results
                    await page.goto(search_url, wait_until="networkidle", timeout=30000)
                    await page.wait_for_timeout(1000)
                
                # Check for next page
                next_page_url = await check_next_page(page)
                
                if not next_page_url:
                    print("\n✅ Reached last page!")
                    break
                
                print(f"\n⬇️  Moving to next page...")
                await page.goto(next_page_url, wait_until="networkidle", timeout=30000)
                await page.wait_for_timeout(1000)
                page_number += 1
            
            print(f"\n🎉 Scraping completed!")
            print(f"📊 Total new companies added: {total_scraped}")
            print(f"💾 Data saved to: {EXCEL_FILE}")
            
        except Exception as e:
            print(f"\n❌ Error during scraping: {str(e)}")
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
