import os
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

load_dotenv()

BROWSERSTACK_USERNAME = os.getenv("BROWSERSTACK_USERNAME")
BROWSERSTACK_ACCESS_KEY = os.getenv("BROWSERSTACK_ACCESS_KEY")

ELPAIS_URL = "https://elpais.com"
OPINION_URL = "https://elpais.com/opinion/"


def build_local_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def accept_cookie_banner(driver):
    try:
        accept_button = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.ID, "didomi-notice-agree-button"))
        )
        accept_button.click()
        print("Cookie banner dismissed.")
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


def navigate_to_opinion(driver):
    print("Navigating to Opinion section...")
    driver.get(OPINION_URL)
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "article"))
    )
    print("Opinion section loaded.")


def main():
    driver = build_local_driver()
    try:
        print(f"Opening {ELPAIS_URL} ...")
        driver.get(ELPAIS_URL)

        accept_cookie_banner(driver)
        verify_spanish_language(driver)

        navigate_to_opinion(driver)

        print("Done.")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
