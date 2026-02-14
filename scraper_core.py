import requests
from bs4 import BeautifulSoup
import time
import re
import threading
import concurrent.futures
from datetime import datetime
import json

class ScraperCore:
    def __init__(self, db, config, log_callback=None):
        self.db = db
        self.config = config
        self.log_callback = log_callback
        self.print_lock = threading.Lock()
        self.all_results = {}
        self.is_running = False
    
    def log(self, message):
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_msg = f"[{timestamp}] {message}"
        if self.log_callback:
            self.log_callback(log_msg)
        print(log_msg)
    
    def format_keyword(self, keyword):
        formatted = keyword.strip().lower().replace(' ', '-')
        formatted = re.sub(r'[^a-z0-9-]', '', formatted)
        return formatted
    
    def scrape_page_for_company_urls(self, url, keyword):
        company_urls = []
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=self.config['request_timeout'])
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            if soup.find(string=lambda text: text and "No results found" in text):
                return [], None
            
            company_links = soup.find_all('a', href=lambda href: href and href.startswith('/company/'))
            
            for link in company_links:
                full_url = 'https://www.hotfrog.com' + link['href']
                if full_url not in company_urls:
                    company_urls.append(full_url)
            
            next_page = None
            pagination = soup.find('ul', class_='pagination')
            if pagination:
                next_buttons = pagination.find_all('a', string='›')
                for btn in next_buttons:
                    if 'disabled' not in btn.get('class', []):
                        next_page = 'https://www.hotfrog.com' + btn['href'] if btn['href'].startswith('/') else btn['href']
                        break
            
            if not next_page and '/search/us/' in url:
                url_parts = url.split('/')
                if len(url_parts) > 0 and url_parts[-1].isdigit():
                    current_page = int(url_parts[-1])
                    url_parts[-1] = str(current_page + 1)
                    next_page = '/'.join(url_parts)
            
            if len(company_urls) == 0:
                next_page = None
            
            return company_urls, next_page
        
        except Exception as e:
            self.log(f"Error scraping {url}: {e}")
            return [], None
    
    def process_keyword(self, keyword):
        formatted_keyword = self.format_keyword(keyword)
        start_url = f'https://www.hotfrog.com/search/us/{formatted_keyword}/0'
        current_url = start_url
        page_count = 1
        keyword_urls = []
        
        while current_url and self.is_running:
            self.log(f"Scraping page {page_count} for '{keyword}'")
            company_urls, next_page = self.scrape_page_for_company_urls(current_url, keyword)
            
            if next_page is None and not company_urls:
                break
            
            if company_urls:
                keyword_urls.extend(company_urls)
            
            current_url = next_page
            if not next_page:
                break
            
            page_count += 1
            time.sleep(1)
        
        self.log(f"Completed '{keyword}': {len(keyword_urls)} URLs")
        
        with self.print_lock:
            self.all_results[keyword] = keyword_urls
        
        return keyword, len(keyword_urls)
    
    def extract_company_data(self, html_content, url):
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            data = {'url': url, 'title': '', 'category': '', 'phone': '', 'website': ''}
            
            title_element = soup.select_one('strong.lead.hfhl')
            if title_element:
                data['title'] = title_element.text.strip()
            else:
                title_element = soup.select_one('h1.h4')
                if title_element:
                    data['title'] = title_element.text.strip()
            
            category_element = soup.find('p', string=lambda text: text and 'Category:' in text if text else False)
            if category_element:
                category_match = re.search(r'Category:\s*([^<]+)', category_element.text)
                if category_match:
                    data['category'] = category_match.group(1).strip()
            
            phone_element = soup.find('dt', string='Phone')
            if phone_element and phone_element.find_next('dd'):
                data['phone'] = phone_element.find_next('dd').text.strip()
            
            website_element = soup.find('dt', string='Website')
            if website_element and website_element.find_next('dd'):
                website_a = website_element.find_next('dd').find('a')
                if website_a and website_a.has_attr('href'):
                    data['website'] = website_a['href']
            
            return data
        except Exception as e:
            return {'url': url, 'title': 'ERROR', 'category': '', 'phone': '', 'website': ''}
    
    def process_company(self, url, keyword):
        try:
            if self.db.company_exists(url):
                return True
            
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(url, headers=headers, timeout=self.config['request_timeout'])
            response.raise_for_status()
            
            data = self.extract_company_data(response.text, url)
            
            if data['title'] and data['title'] != 'ERROR':
                self.db.add_company(data['url'], data['title'], data['category'], 
                                   data['phone'], data['website'], keyword)
            
            return True
        except Exception as e:
            return False
    
    def scrape_companies(self, keywords):
        self.is_running = True
        self.all_results = {}
        self.log("Starting company URL scraping...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.config['max_workers_keywords']) as executor:
            futures = {executor.submit(self.process_keyword, kw): kw for kw in keywords}
            for future in concurrent.futures.as_completed(futures):
                if not self.is_running:
                    break
                try:
                    future.result()
                except Exception as e:
                    self.log(f"Error: {e}")
        
        if not self.is_running:
            self.log("Scraping stopped by user")
            return
        
        self.log("Extracting company data...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.config['max_workers_data']) as executor:
            futures = []
            for keyword, urls in self.all_results.items():
                for url in urls:
                    if not self.is_running:
                        break
                    futures.append(executor.submit(self.process_company, url, keyword))
            
            for future in concurrent.futures.as_completed(futures):
                if not self.is_running:
                    break
        
        self.log("Company scraping complete!")
        self.is_running = False
    
    def scrape_emails(self, domains):
        self.is_running = True
        self.log("Starting email scraping...")
        
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        image_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.bmp', '.webp', '.avif')
        
        def process_domain(domain):
            if self.db.email_exists(domain):
                return
            
            for page in self.config['email_pages']:
                if not self.is_running:
                    break
                
                url = f"https://{domain}{page}"
                try:
                    response = requests.get(url, timeout=10)
                    response.raise_for_status()
                    emails = re.findall(email_pattern, response.text)
                    filtered_emails = [e for e in emails if not e.lower().endswith(image_extensions)]
                    
                    if filtered_emails:
                        for email in filtered_emails:
                            self.db.add_email(domain, email)
                        self.log(f"Found {len(filtered_emails)} emails for {domain}")
                        break
                except:
                    pass
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(process_domain, domain) for domain in domains]
            for future in concurrent.futures.as_completed(futures):
                if not self.is_running:
                    break
        
        self.log("Email scraping complete!")
        self.is_running = False
    
    def stop(self):
        self.is_running = False
        self.log("Stopping scraper...")
