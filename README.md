# Vision.net.sa Web Scraper

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browsers
```bash
playwright install chromium
```

### 3. Run the Scraper
```bash
python v.py
```

## Features

✅ **Search-based scraping** - Enter any search term (قهوة, عسل, etc.)
✅ **Auto pagination** - Scrapes all pages automatically
✅ **Contact extraction** - Gets phone numbers from company pages
✅ **Excel export** - Saves data to `companies_data.xlsx`
✅ **Resume capability** - Never loses data, can stop/resume anytime
✅ **Duplicate prevention** - Won't re-scrape already processed companies
✅ **Progress tracking** - Shows real-time scraping progress

## Output

The script creates `companies_data.xlsx` with columns:
- **Company Name** - Name of the business
- **Phone** - Contact phone number
- **URL** - Link to the company page
- **Scraped Date** - When it was scraped

## How It Works

1. User enters search term (e.g., "قهوة")
2. Script navigates to https://vision.net.sa/stores?q=...
3. Scrapes all company cards from search results
4. For each company:
   - Clicks on the company link
   - Extracts phone number
   - Saves to Excel
   - Returns to search results
5. Moves to next page and repeats
6. If script stops, just run it again - it won't re-scrape existing data!

## Resume Data

If the script stops mid-way:
- ✅ All completed data is saved in Excel
- ✅ Next run will skip already-scraped companies
- ✅ Continue from where you left off

## Notes

- The browser window will be visible during scraping
- Phone numbers are automatically extracted
- You can modify the search term each time you run the script
- Data is never lost once saved to Excel
