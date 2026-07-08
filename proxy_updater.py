import requests
import json
import time
import os
import random
import concurrent.futures

PROXY_FILE = "/home/ubuntu/upload/proxy.json"
TEST_URL = "https://portal-as.ruijienetworks.com/api/auth/captcha/image" # Testing against the actual target

def get_free_proxies():
    print("Fetching free proxies...")
    urls = [
        "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=1000&country=all&ssl=all&anonymity=all",
        "https://www.proxy-list.download/api/v1/get?type=http",
        "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/http.txt",
        "https://raw.githubusercontent.com/shiftytr/proxy-list/master/proxy.txt"
    ]
    
    proxies = []
    for url in urls:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                lines = response.text.strip().split('\n')
                proxies.extend([line.strip() for line in lines if line.strip()])
        except Exception as e:
            print(f"Error fetching from {url}: {e}")
            
    return list(set(proxies))

def test_proxy(proxy_url):
    try:
        proxies = {
            "http": f"http://{proxy_url}",
            "https": f"http://{proxy_url}"
        }
        # Test against the actual target to ensure it's not banned
        response = requests.get(TEST_URL, proxies=proxies, timeout=5)
        # If we get a valid response (even if it's a 403 but not a connection error, it might be working)
        # But for reliability, we want a 200 OK for the image
        return response.status_code == 200
    except:
        return False

def update_proxy_file():
    proxies = get_free_proxies()
    print(f"Found {len(proxies)} proxies. Testing concurrently...")
    
    random.shuffle(proxies)
    valid_proxy = None
    
    # Use ThreadPoolExecutor for faster concurrent testing
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        # Test first 100 proxies
        future_to_proxy = {executor.submit(test_proxy, p): p for p in proxies[:100]}
        for future in concurrent.futures.as_completed(future_to_proxy):
            p = future_to_proxy[future]
            try:
                if future.result():
                    valid_proxy = f"http://{p}"
                    print(f"Found working proxy: {valid_proxy}")
                    # Stop other tests once we find one
                    executor.shutdown(wait=False, cancel_futures=True)
                    break
            except Exception as e:
                pass
    
    if valid_proxy:
        proxy_settings = {
            "enabled": True,
            "url": valid_proxy,
            "updated_at": time.time()
        }
        with open(PROXY_FILE, 'w') as f:
            json.dump(proxy_settings, f, indent=2)
        print(f"Updated {PROXY_FILE} with new working proxy.")
        return True
    else:
        print("No working proxy found. Keeping current settings but disabled.")
        return False

if __name__ == "__main__":
    update_proxy_file()
