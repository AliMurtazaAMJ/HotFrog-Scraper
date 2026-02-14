# HotFrog Scraper

A modern web scraping application with GUI for extracting business contact information from HotFrog directory.

## Features

- 🎨 Modern GUI with PyWebView
- 🗄️ SQLite database for data storage
- 🔄 Multi-threaded scraping
- 📧 Email extraction from domains
- 📊 Real-time statistics
- 💾 CSV export functionality
- ⚙️ Configurable settings

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python main.py
```

## Application Structure

```
HotFrog Scaping/
├── main.py                    # Main application with PyWebView
├── database.py                # SQLite database handler
├── scraper_core.py            # Core scraping functionality
├── index.html                 # UI interface
├── config.json                # Configuration file
├── hotfrog_data.db           # SQLite database (auto-created)
├── requirements.txt           # Python dependencies
└── README.md                  # Documentation
```

## Features Overview

### Company Scraper
- Search by keywords
- Multi-threaded URL collection
- Automatic data extraction (title, category, phone, website)
- Real-time logging

### Email Scraper
- Extract emails from domains
- Multiple page scanning
- Duplicate prevention
- Batch processing

### Data Management
- View all scraped data
- Export to CSV
- Real-time statistics
- Clear data option

### Settings
- Adjust worker threads
- Configure timeouts
- Customize scraping behavior

## Configuration

Edit `config.json` to customize:

```json
{
  "max_workers_keywords": 10,
  "max_workers_data": 50,
  "request_timeout": 30,
  "email_pages": ["/contact/", "/contact-us/", ...]
}
```

## Database Schema

### Companies Table
- url, title, category, phone, website, keyword, created_at

### Emails Table
- domain, email, created_at

### Keywords Table
- keyword, status, created_at

## Export Files

- `exported_companies.csv` - Company data export
- `exported_emails.csv` - Email data export

## Notes

- Respect website terms of service
- Use appropriate delays between requests
- Monitor resource usage with high thread counts
- Data is stored persistently in SQLite database

## Dependencies

- requests==2.31.0
- beautifulsoup4==4.12.2
- pywebview==4.4.1

## Screenshots

The application features a modern, intuitive interface with:
- Dashboard with real-time statistics
- Company scraper with keyword input
- Email scraper with domain input
- Data viewer with export options
- Settings panel for configuration

## How It Works

### Company Scraping
1. Enter keywords (one per line) in the Scraper tab
2. Click "Start Scraping" to begin
3. The app will:
   - Search HotFrog for each keyword
   - Collect all company profile URLs
   - Extract company details (name, category, phone, website)
   - Store data in SQLite database
4. View results in the "View Data" tab
5. Export to CSV when needed

### Email Scraping
1. Enter domains (one per line) in the Email Scraper tab
2. Click "Start Email Scraping"
3. The app will:
   - Visit multiple pages on each domain
   - Extract email addresses
   - Filter out invalid emails
   - Store unique emails in database
4. View and export results from "View Data" tab

## Troubleshooting

### Application won't start
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version (3.8+ recommended)

### Scraping is slow
- Increase worker threads in Settings
- Check your internet connection
- Some websites may have rate limiting

### No data appearing
- Check the log console for errors
- Verify keywords/domains are correct
- Ensure database file has write permissions

## License

Use responsibly and ethically. Respect website terms of service and robots.txt files.
