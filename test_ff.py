import os
import glob
import sqlite3
import tempfile
import shutil

def extract_firefox_cookies_direct():
    appdata = os.getenv('APPDATA', '')
    if not appdata:
        print("No APPDATA")
        return {}
    
    profiles_path = os.path.join(appdata, 'Mozilla', 'Firefox', 'Profiles')
    cookie_files = glob.glob(os.path.join(profiles_path, '*', 'cookies.sqlite'))
    
    cookie_dict = {}
    for db_path in cookie_files:
        try:
            temp_db = tempfile.mktemp(suffix=".sqlite")
            shutil.copy2(db_path, temp_db)
            conn = sqlite3.connect(temp_db)
            cursor = conn.cursor()
            cursor.execute("SELECT name, value FROM moz_cookies WHERE host LIKE '%x.com' OR host LIKE '%twitter.com'")
            for row in cursor.fetchall():
                cookie_dict[row[0]] = row[1]
            conn.close()
            os.remove(temp_db)
        except Exception as e:
            print("Error reading db:", db_path, e)
            pass
            
    return cookie_dict

print(extract_firefox_cookies_direct())
