import webview
import json
import csv
import threading
from database import Database
from scraper_core import ScraperCore

class API:
    def __init__(self):
        self.db = Database()
        self.load_config()
        self._window = None
        self._scraper = None
    
    def load_config(self):
        try:
            with open('config.json', 'r') as f:
                self.config = json.load(f)
        except:
            self.config = {
                'max_workers_keywords': 10,
                'max_workers_data': 50,
                'request_timeout': 30,
                'email_pages': ['/contact/', '/contact-us/', "/write-for-us/", "/contact/", "/contribute/", "/contact-us/",]
            }
    
    def save_config(self):
        with open('config.json', 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def _init_scraper(self):
        if self._scraper is None:
            self._scraper = ScraperCore(self.db, self.config, self.log_to_ui)
    
    def log_to_ui(self, message):
        if self._window:
            msg = message.replace(chr(39), chr(34)).replace('\n', '\\n')
            self._window.evaluate_js(f"window.logMessage('{msg}')")
    
    def log_to_email_ui(self, message):
        if self._window:
            msg = message.replace(chr(39), chr(34)).replace('\n', '\\n')
            self._window.evaluate_js(f"window.logMessage('{msg}', 'email-log')")
    
    def start_scraping(self, keywords):
        self._init_scraper()
        for kw in keywords:
            self.db.add_keyword(kw)
        
        thread = threading.Thread(target=self._scraper.scrape_companies, args=(keywords,))
        thread.daemon = True
        thread.start()
        return "Scraping started..."
    
    def start_email_scraping(self, domains):
        self._init_scraper()
        self._scraper.log_callback = self.log_to_email_ui
        thread = threading.Thread(target=self._scraper.scrape_emails, args=(domains,))
        thread.daemon = True
        thread.start()
        self._scraper.log_callback = self.log_to_ui
        return "Email scraping started..."
    
    def stop_scraping(self):
        if self._scraper:
            self._scraper.stop()
        return "Stopping..."
    
    def get_companies(self):
        return self.db.get_all_companies()
    
    def get_emails(self):
        return self.db.get_all_emails()
    
    def get_stats(self):
        return self.db.get_stats()
    
    def export_data(self, data_type):
        try:
            if data_type == 'companies':
                companies = self.db.get_all_companies()
                with open('exported_companies.csv', 'w', newline='', encoding='utf-8') as f:
                    if companies:
                        writer = csv.DictWriter(f, fieldnames=companies[0].keys())
                        writer.writeheader()
                        writer.writerows(companies)
                return f"Exported {len(companies)} companies to exported_companies.csv"
            elif data_type == 'emails':
                emails = self.db.get_all_emails()
                with open('exported_emails.csv', 'w', newline='', encoding='utf-8') as f:
                    if emails:
                        writer = csv.DictWriter(f, fieldnames=emails[0].keys())
                        writer.writeheader()
                        writer.writerows(emails)
                return f"Exported {len(emails)} emails to exported_emails.csv"
        except Exception as e:
            return f"Export failed: {str(e)}"
    
    def save_settings(self, settings):
        self.config['max_workers_keywords'] = settings['max_workers_keywords']
        self.config['max_workers_data'] = settings['max_workers_data']
        self.config['request_timeout'] = settings['request_timeout']
        self.save_config()
        return "Settings saved successfully!"
    
    def clear_all_data(self):
        self.db.clear_all_data()
        return "All data cleared!"

def main():
    api = API()
    window = webview.create_window(
        'HotFrog Scraper',
        'index.html',
        width=1400,
        height=900,
        resizable=True,
        js_api=api
    )
    api._window = window
    webview.start()

if __name__ == '__main__':
    main()
