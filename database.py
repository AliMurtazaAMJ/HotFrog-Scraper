import sqlite3
import threading
from contextlib import contextmanager

class Database:
    def __init__(self, db_name='hotfrog_data.db'):
        self.db_name = db_name
        self.lock = threading.Lock()
        self.init_db()
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT,
                    category TEXT,
                    phone TEXT,
                    website TEXT,
                    keyword TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT NOT NULL,
                    email TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(domain, email)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def add_company(self, url, title, category, phone, website, keyword):
        with self.lock:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute('''
                        INSERT INTO companies (url, title, category, phone, website, keyword)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (url, title, category, phone, website, keyword))
                    conn.commit()
                    return True
                except sqlite3.IntegrityError:
                    return False
    
    def add_email(self, domain, email):
        with self.lock:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute('''
                        INSERT INTO emails (domain, email)
                        VALUES (?, ?)
                    ''', (domain, email))
                    conn.commit()
                    return True
                except sqlite3.IntegrityError:
                    return False
    
    def add_keyword(self, keyword):
        with self.lock:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute('INSERT INTO keywords (keyword) VALUES (?)', (keyword,))
                    conn.commit()
                    return True
                except sqlite3.IntegrityError:
                    return False
    
    def get_all_companies(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM companies ORDER BY created_at DESC')
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_emails(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM emails ORDER BY created_at DESC')
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_keywords(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM keywords ORDER BY created_at DESC')
            return [dict(row) for row in cursor.fetchall()]
    
    def company_exists(self, url):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM companies WHERE url = ?', (url,))
            return cursor.fetchone() is not None
    
    def email_exists(self, domain):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM emails WHERE domain = ?', (domain,))
            return cursor.fetchone() is not None
    
    def get_stats(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) as count FROM companies')
            companies_count = cursor.fetchone()['count']
            cursor.execute('SELECT COUNT(*) as count FROM emails')
            emails_count = cursor.fetchone()['count']
            cursor.execute('SELECT COUNT(*) as count FROM keywords')
            keywords_count = cursor.fetchone()['count']
            return {
                'companies': companies_count,
                'emails': emails_count,
                'keywords': keywords_count
            }
    
    def clear_all_data(self):
        with self.lock:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM companies')
                cursor.execute('DELETE FROM emails')
                cursor.execute('DELETE FROM keywords')
                conn.commit()
