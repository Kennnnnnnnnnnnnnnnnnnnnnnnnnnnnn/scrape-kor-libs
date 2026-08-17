"""
광주광역시 공공도서관 스크래퍼 모듈
광주광역시립도서관, 광산구립도서관, 남구립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


class GwangjuScraper(LibraryScraper):
    """광주광역시립도서관 스크래퍼 (citylib.gwangju.kr)"""
    def __init__(self):
        super().__init__(region_name="광주광역시립도서관", base_url="https://citylib.gwangju.kr/search/searchResult.do")
        self._session = requests.Session()

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        try:
            r = self._session.get(self.base_url, params={"searchKeyword": query, "searchType": "SIMPLE"}, timeout=12, verify=False)
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("div.book_dataInner, ul.result_list > li, table tbody tr")
            books = []
            for item in items:
                tit = item.select_one("dt.tit a, a.tit, span.tit")
                btitle = tit.text.strip() if tit else ""
                if btitle:
                    b = BookInfo(region="광주광역시")
                    b.title = btitle
                    b.library = "광주광역시립도서관"
                    books.append(b)
            return len(books), books
        except Exception:
            return 0, []


class GwangsanScraper(LibraryScraper):
    """광주 광산구립도서관 스크래퍼 (lib.gwangsan.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="광산구립도서관",
            base_url="https://lib.gwangsan.go.kr/main/bookSearch"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {"query": query}
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.gwangsan.go.kr/main'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 광산구립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        lines = [line.strip() for line in soup.text.split("\n") if line.strip()]
        books = []
        for idx, line in enumerate(lines):
            if query in line and len(line) < 150:
                book_title = line
                book_author = lines[idx+1] if idx+1 < len(lines) else ""
                lib_name = "광산구립도서관"

                book = BookInfo(region="광주광역시")
                book.title = book_title
                book.author = book_author
                book.library = lib_name
                books.append(book)

        return total_count if total_count > 0 else len(books), books


class NamguScraper(LibraryScraper):
    """광주 남구립도서관 스크래퍼 (lib.namgu.gwangju.kr)"""
    def __init__(self):
        super().__init__(
            region_name="남구립도서관",
            base_url="https://lib.namgu.gwangju.kr/main/bookSearch"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {"query": query}
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.namgu.gwangju.kr/main'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 남구립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        lines = [line.strip() for line in soup.text.split("\n") if line.strip()]
        books = []
        for idx, line in enumerate(lines):
            if query in line and len(line) < 150:
                book_title = line
                book_author = lines[idx+1] if idx+1 < len(lines) else ""
                lib_name = "남구립도서관"

                book = BookInfo(region="광주광역시")
                book.title = book_title
                book.author = book_author
                book.library = lib_name
                books.append(book)

        return total_count if total_count > 0 else len(books), books


# 스크래퍼 등록
register_scraper("광주광역시립도서관", GwangjuScraper, metro_name="광주광역시")
register_scraper("광산구립도서관", GwangsanScraper, metro_name="광주광역시")
register_scraper("남구립도서관", NamguScraper, metro_name="광주광역시")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"광주광역시립도서관", "광산구립도서관", "남구립도서관"}
for lib_name in METRO_MAP.get("광주광역시", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="광주광역시")
        register_scraper(lib_name, _Scraper, metro_name="광주광역시")
