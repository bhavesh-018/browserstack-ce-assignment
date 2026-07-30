import os
import re
import concurrent.futures
from collections import Counter
from dotenv import load_dotenv
from googletrans import Translator
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import requests

load_dotenv()

BROWSERSTACK_USERNAME = os.getenv("BROWSERSTACK_USERNAME")
BROWSERSTACK_ACCESS_KEY = os.getenv("BROWSERSTACK_ACCESS_KEY")

ELPAIS_URL = "https://elpais.com"
OPINION_URL = "https://elpais.com/opinion/"
IMAGES_DIR = "images"


def build_local_driver():
    options = webdriver.ChromeOptions()
    options.page_load_strategy = 'eager'  # Don't wait for slow trackers to load
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--lang=es")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_experimental_option("prefs", {"intl.accept_languages": "es,es-ES"})
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    return driver


def build_remote_driver(env_config):
    bstack_options = {
        "os": env_config.get("os"),
        "osVersion": env_config.get("osVersion"),
        "deviceName": env_config.get("deviceName"),
        "realMobile": env_config.get("realMobile"),
        "browserVersion": env_config.get("browserVersion", "latest"),
        "projectName": "ElPais Web Scraper",
        "buildName": "Parallel Execution Build",
        "sessionName": env_config.get("name"),
        "userName": BROWSERSTACK_USERNAME,
        "accessKey": BROWSERSTACK_ACCESS_KEY,
    }
    
    # Filter out None values to prevent NilClass errors on BrowserStack
    bstack_options = {k: v for k, v in bstack_options.items() if v is not None}
    
    # Use appropriate options class based on browser
    browser = env_config.get("browserName", "").lower()
    if browser == "chrome":
        options = webdriver.ChromeOptions()
        options.add_argument("--lang=es")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_experimental_option("prefs", {"intl.accept_languages": "es,es-ES"})
    elif browser == "safari":
        options = webdriver.SafariOptions()
    elif browser == "edge":
        options = webdriver.EdgeOptions()
    elif browser == "firefox":
        options = webdriver.FirefoxOptions()
    else:
        # Default fallback, usually works for mobile apps too if specified properly
        options = webdriver.ChromeOptions() 

    options.set_capability("bstack:options", bstack_options)
    
    url = f"https://{BROWSERSTACK_USERNAME}:{BROWSERSTACK_ACCESS_KEY}@hub-cloud.browserstack.com/wd/hub"
    return webdriver.Remote(command_executor=url, options=options)


def accept_cookie_banner(driver):
    try:
        accept_button = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.ID, "didomi-notice-agree-button"))
        )
        accept_button.click()
        print("Cookie banner dismissed.")
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except Exception:
        print("No cookie banner found, continuing.")


def verify_spanish_language(driver):
    html_element = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "html"))
    )
    lang = html_element.get_attribute("lang")
    if lang and lang.startswith("es"):
        print(f"Language confirmed: {lang}")
    else:
        print(f"Warning: unexpected language attribute '{lang}'")



def scrape_opinion_articles(driver):
    article_elements = driver.find_elements(By.CSS_SELECTOR, "article.c")

    articles = []
    for element in article_elements:
        if len(articles) == 5:
            break

        try:
            title_anchor = element.find_element(By.CSS_SELECTOR, "h2.c_t a")
        except NoSuchElementException:
            continue

        title = title_anchor.text.strip()
        url = title_anchor.get_attribute("href")

        if not title:
            continue

        try:
            content = element.find_element(By.CSS_SELECTOR, "p.c_d").text.strip()
        except NoSuchElementException:
            content = ""

        try:
            img_url = element.find_element(By.CSS_SELECTOR, "img.c_m_e").get_attribute("src")
        except NoSuchElementException:
            img_url = None

        articles.append({
            "title": title,
            "content": content,
            "url": url,
            "image_url": img_url,
        })

    return articles


def translate_titles(articles):
    translator = Translator()
    print("\nTranslating article titles...")
    for article in articles:
        try:
            result = translator.translate(article["title"], src="es", dest="en")
            article["translated_title"] = result.text
        except Exception as e:
            print(f"  Translation failed for '{article['title']}': {e}")
            article["translated_title"] = ""


def print_articles(articles):
    for i, article in enumerate(articles, start=1):
        print(f"\n--- Article {i} ---")
        print(f"Title (ES): {article['title']}")
        print(f"Title (EN): {article.get('translated_title', '')}")
        print(f"Content:    {article['content'] or '(no teaser available)'}")
        print(f"URL:        {article['url']}")


def analyze_repeated_words(articles):
    all_words = []
    for article in articles:
        title = article.get("translated_title", "")
        words = re.findall(r"[a-zA-Z]+", title.lower())
        all_words.extend(words)

    word_counts = Counter(all_words)
    repeated = {word: count for word, count in word_counts.items() if count > 2}

    print("\nWords repeated more than twice across all translated titles:")
    if repeated:
        for word, count in sorted(repeated.items(), key=lambda x: -x[1]):
            print(f"  '{word}': {count} times")
    else:
        print("  (none found)")


def download_image(url, filepath):
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    with open(filepath, "wb") as f:
        f.write(response.content)


def save_article_images(articles, env_name):
    target_dir = os.path.join(IMAGES_DIR, env_name.replace(" ", "_").lower())
    os.makedirs(target_dir, exist_ok=True)
    
    for i, article in enumerate(articles, start=1):
        if not article["image_url"]:
            print(f"[{env_name}] Article {i}: no image available.")
            continue
        filepath = os.path.join(target_dir, f"article_{i}.jpg")
        try:
            download_image(article["image_url"], filepath)
            print(f"[{env_name}] Article {i}: image saved → {filepath}")
        except Exception as e:
            print(f"[{env_name}] Article {i}: failed to download image — {e}")


def run_scraper(driver, env_name="Local"):
    try:
        print(f"[{env_name}] Opening {OPINION_URL} ...")
        driver.get(OPINION_URL)

        accept_cookie_banner(driver)
        verify_spanish_language(driver)

        print(f"[{env_name}] Waiting for articles to load...")
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "article.c"))
        )
        print(f"[{env_name}] Opinion section loaded.")

        print(f"\n[{env_name}] Scraping first 5 articles...")
        articles = scrape_opinion_articles(driver)
        print(f"[{env_name}] Found {len(articles)} articles.\n")

        translate_titles(articles)
        print_articles(articles)
        analyze_repeated_words(articles)

        print(f"\n[{env_name}] Downloading cover images...")
        save_article_images(articles, env_name)

    except Exception as e:
        print(f"[{env_name}] Execution failed: {e}")
    finally:
        driver.quit()


def execute_remote(env_config):
    env_name = env_config.get("name", "Unknown")
    try:
        driver = build_remote_driver(env_config)
        run_scraper(driver, env_name)
    except Exception as e:
        print(f"[{env_name}] Failed to start session: {e}")


def main():
    if BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY:
        print("BrowserStack credentials found. Running in parallel across environments...\n")
        environments = [
            {
                "browserName": "Chrome",
                "os": "Windows",
                "osVersion": "11",
                "name": "Windows 11 Chrome"
            },
            {
                "browserName": "Safari",
                "os": "OS X",
                "osVersion": "Ventura",
                "name": "macOS Ventura Safari"
            },
            {
                "browserName": "chrome",
                "deviceName": "Samsung Galaxy S22",
                "osVersion": "12.0",
                "realMobile": "true",
                "name": "Android Samsung S22"
            },
            {
                "browserName": "safari",
                "deviceName": "iPhone 14",
                "osVersion": "16",
                "realMobile": "true",
                "name": "iOS iPhone 14"
            }
        ]
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(environments)) as executor:
            executor.map(execute_remote, environments)
            
        print("\nParallel execution completed.")
    else:
        print("No BrowserStack credentials found. Running locally...\n")
        driver = build_local_driver()
        run_scraper(driver, "Local")


if __name__ == "__main__":
    main()
