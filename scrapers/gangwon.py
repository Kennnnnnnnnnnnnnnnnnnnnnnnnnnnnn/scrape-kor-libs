"""
강원특별자치도 공공도서관 스크래퍼 모듈
춘천시립도서관, 원주시립도서관, 강릉시립도서관, 강원특별자치도교육청도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


class ChuncheonScraper(LibraryScraper):
    """강원 춘천시립도서관 스크래퍼 (library.chuncheon.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="춘천시립도서관",
            base_url="https://library.chuncheon.go.kr/search/book-search/librarybook/"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "searchTxt": query,
            "searchType": "ALL"
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://library.chuncheon.go.kr/'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 춘천시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.select("ul.result_list > li, table tbody tr, div.book_info, li")
        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            if query not in txt:
                continue

            tit_tag = item.select_one("dt.tit, a.title, .tit, strong, a")
            book_title = tit_tag.text.strip() if tit_tag else ""

            if not book_title or len(book_title) < 2:
                lines = [l.strip() for l in item.text.split("\n") if l.strip()]
                book_title = lines[0] if lines else ""

            if not book_title:
                continue

            m_auth = re.search(r"저자\s*:?\s*([^|]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"소장도서관\s*:?\s*([^|]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "춘천시립도서관"

            m_call = re.search(r"청구기호\s*:?\s*([^|]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            book = BookInfo(region="강원특별자치도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# 스크래퍼 등록
register_scraper("춘천시립도서관", ChuncheonScraper, metro_name="강원특별자치도")
register_scraper("원주시립도서관", ChuncheonScraper, metro_name="강원특별자치도")
register_scraper("강릉시립도서관", ChuncheonScraper, metro_name="강원특별자치도")
register_scraper("강원특별자치도교육청도서관", ChuncheonScraper, metro_name="강원특별자치도")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"춘천시립도서관", "원주시립도서관", "강릉시립도서관", "강원특별자치도교육청도서관"}
for lib_name in METRO_MAP.get("강원특별자치도", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="강원특별자치도")
        register_scraper(lib_name, _Scraper, metro_name="강원특별자치도")
