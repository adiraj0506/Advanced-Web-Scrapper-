import pandas as pd
import requests
from bs4 import BeautifulSoup
import sqlite3
import time
from urllib.parse import urljoin

BASE_URL = "https://books.toscrape.com/catalogue/"


def get_soup(url):
    response = requests.get(url)
    response.raise_for_status()  # raise error if request fails
    soup = BeautifulSoup(response.text, "html.parser")
    return soup


def get_book_links(page_url):
    soup = get_soup(page_url)
    book_links = []
    links = soup.select('article.product_pod h3 a')
    for a in links:
        rel_url = a["href"]
        full_url = urljoin(page_url, rel_url)  # safer than BASE_URL
        book_links.append(full_url)
    return book_links


def parse_book_page(book_url):
    soup = get_soup(book_url)

    title = soup.h1.text.strip()
    price = soup.select_one("p.price_color").text.strip()
    availability = soup.select_one("p.instock.availability").get_text(strip=True)
    description = soup.select_one("div#product_description")
    description_text = ""
    if description:
        description_text = description.find_next_sibling("p").text.strip()
    rating = soup.select_one("p.star-rating")["class"][-1].strip()
    category = soup.select("ul.breadcrumb li")[-2].text.strip()

    return {
        'title': title,
        'price': price,
        'availability': availability,
        'rating': rating,
        'description': description_text,
        'category': category,
        'url': book_url
    }


def scrap_all_books():
    all_books = []
    limit = int(input("Enter the number of pages to scrape = "))
    print("SCRAPING IN PROGRESS...")
    for i in range(1, limit + 1):
        page_url = f"{BASE_URL}page-{i}.html"
        book_links = get_book_links(page_url)
        for link in book_links:
            book_detail = parse_book_page(link)
            all_books.append(book_detail)
            time.sleep(0.5)  # be polite
    return all_books


def save_to_csv(books, filename="books.csv"):
    df = pd.DataFrame(books)
    df.to_csv(filename, index=False)
    print(f"Saved {len(df)} books to {filename}")


def save_to_db(books, dbname="books.sqlite"):
    conn = sqlite3.connect(dbname)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS books(
        title TEXT,
        price TEXT,
        availability TEXT,
        rating TEXT,
        description TEXT,
        category TEXT,
        url TEXT
    )''')

    cur.execute("DELETE FROM books")  # clear old records
    conn.commit()

    cur.executemany(
        "INSERT INTO books VALUES (?,?,?,?,?,?,?)",
        [(b['title'], b['price'], b['availability'], b['rating'],
          b['description'], b['category'], b['url']) for b in books]
    )
    conn.commit()
    conn.close()
    print(f"Saved {len(books)} books to {dbname}")


if __name__ == "__main__":
    books = scrap_all_books()
    print("Book scraping done....saving data")
    save_to_csv(books, "books.csv")
    save_to_db(books, "books.sqlite")
    print("Data saved successfully")
