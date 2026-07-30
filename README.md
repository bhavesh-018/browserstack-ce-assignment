# BrowserStack Web Scraper

Hey there! This is a web scraping project built for a BrowserStack assignment. It uses Selenium to scrape the Opinion section of El País, translates the article titles to English, counts repeated words, and downloads the cover images.

The coolest part? It runs in parallel across multiple devices and browsers (Windows, Mac, iOS, and Android) using BrowserStack Automate.

## Getting Started

1. Set up a virtual environment and install the dependencies:
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

2. Create a `.env` file in the root directory and add your BrowserStack credentials:
```env
BROWSERSTACK_USERNAME=your_username
BROWSERSTACK_ACCESS_KEY=your_access_key
```

3. Run the script:
```bash
python main.py
```

That's it! The scraped images will be saved in the `images/` folder, organized by the environment they were scraped from.
