import sys
import os
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.edge.service import Service as EdgeService
    from webdriver_manager.chrome import ChromeDriverManager
    from webdriver_manager.microsoft import EdgeChromiumDriverManager
except ImportError as e:
    print(f"Import Error: {e}")
    sys.exit(1)

def test_chrome():
    print("Testing Chrome...")
    try:
        options = ChromeOptions()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        
        driver_path = ChromeDriverManager().install()
        print(f"Chrome Driver Path: {driver_path}")
        
        service = ChromeService(executable_path=driver_path)
        driver = webdriver.Chrome(service=service, options=options)
        
        driver.get("https://scholar.google.com")
        print(f"Chrome Success! Title: {driver.title}")
        driver.quit()
        return True
    except Exception as e:
        print(f"Chrome Failed: {e}")
        return False

def test_edge():
    print("Testing Edge...")
    try:
        options = EdgeOptions()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        
        driver_path = EdgeChromiumDriverManager().install()
        print(f"Edge Driver Path: {driver_path}")
        
        service = EdgeService(executable_path=driver_path)
        driver = webdriver.Edge(service=service, options=options)
        
        driver.get("https://scholar.google.com")
        print(f"Edge Success! Title: {driver.title}")
        driver.quit()
        return True
    except Exception as e:
        print(f"Edge Failed: {e}")
        return False

if __name__ == "__main__":
    if test_chrome():
        print("PREFERRED_BROWSER=CHROME")
    elif test_edge():
        print("PREFERRED_BROWSER=EDGE")
    else:
        print("NO_BROWSER_FOUND")
        sys.exit(1)
