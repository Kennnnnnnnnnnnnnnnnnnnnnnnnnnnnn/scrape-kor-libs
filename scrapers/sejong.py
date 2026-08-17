"""
세종특별자치시 공공도서관 스크래퍼 모듈
세종특별자치시립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


class SejongScraper(LibraryScraper):
    """세종특별자치시립도서관 스크래퍼 (lib.sejong.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="세종특별자치시립도서관",
            base_url="https://lib.sejong.go.kr/main/site/search/bookSearch.do"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "cmd_name": "bookandnonbooksearch",
            "manage_code": "MS",
            "search_type": "detail",
            "search_item": "search_title",
            "search_txt": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.sejong.go.kr/main/main.do'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 세종시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*건', soup.text) or re.search(r'(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.find_all(lambda tag: tag.name in ['div', 'li', 'tr', 'dl'] and query in tag.text and len(tag.text.strip()) < 400)
        books = []
        seen = set()
        for item in items:
            tit_tag = item.select_one("a, dt, .title, .tit, strong")
            book_title = tit_tag.text.strip() if tit_tag else ""
            if not book_title or len(book_title) < 2 or book_title in seen:
                lines = [l.strip() for l in item.text.split("\n") if l.strip()]
                book_title = lines[0] if lines else ""

            if not book_title or book_title in seen:
                continue

            seen.add(book_title)

            m_auth = re.search(r"저자\s*:?\s*([^|]+)", item.text)
            book_author = m_auth.group(1).strip() if m_auth else ""

            book = BookInfo(region="세종특별자치시")
            book.title = book_title
            book.author = book_author
            book.library = "세종특별자치시립도서관"
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# 스크래퍼 등록
register_scraper("세종특별자치시립도서관", SejongScraper, metro_name="세종특별자치시")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"세종특별자치시립도서관"}
for lib_name in METRO_MAP.get("세종특별자치시", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="세종특별자치시")
        register_scraper(lib_name, _Scraper, metro_name="세종특별자치시")
