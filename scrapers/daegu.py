"""
대구광역시 공공도서관 스크래퍼 모듈
대구광역시립도서관통합포털, 수성구립도서관, 달서구립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


# ========================================================================
# 대구광역시립도서관통합포털 (library.daegu.go.kr)
# ========================================================================

class DaeguScraper(LibraryScraper):
    """대구광역시립도서관통합포털 스크래퍼 (library.daegu.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="대구광역시립도서관통합포털",
            base_url="https://library.daegu.go.kr/228/intro/search/index.do"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "menu_idx": "1",
            "search_text": query,
            "booktype": "BOOK"
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://library.daegu.go.kr/'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 대구광역시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.select("div.bif")
        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            lines = [l.strip() for l in item.text.split("\n") if l.strip()]
            book_title = lines[0] if lines else ""

            if not book_title:
                continue

            m_auth = re.search(r"저자\s*:?\s*([^|]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"소장도서관\s*:?\s*([^|]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "대구광역시립도서관"

            book = BookInfo(region="대구광역시")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 대구 수성구 도서관 (library.daegu.go.kr/suseong)
# ========================================================================

class SuseongScraper(LibraryScraper):
    """대구 수성구 도서관 스크래퍼 (library.daegu.go.kr/suseong)"""
    def __init__(self):
        super().__init__(
            region_name="수성구립도서관",
            base_url="https://library.daegu.go.kr/suseong/intro/search/index.do"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "menu_idx": "13",
            "title": query,
            "search_text": query,
            "booktype": "BOOKANDNONBOOK",
            "rowCount": "100"
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://library.daegu.go.kr/suseong/intro/search/index.do?menu_idx=13'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 수성구립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.content.decode('utf-8', 'ignore'), "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.select("div.bif")
        books = []
        seen_titles_auth = set()
        for item in items:
            span_tit = item.select_one("a span") or item.select_one("a")
            if span_tit:
                book_title = span_tit.get_text(strip=True)
                book_title = re.sub(r"^\[[^\]]+\]\s*", "", book_title).strip()
            else:
                lines = [l.strip() for l in item.text.split("\n") if l.strip()]
                book_title = lines[0] if lines else ""

            if not book_title or book_title == "[도서]":
                continue

            txt = item.text.strip().replace("\n", " ")
            m_auth = re.search(r"저자\s*:?\s*([^|\n]+?)(?=\s*발행|\s*출판|\s*소장|\s*발행처|$)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"소장도서관\s*:?\s*([^|\n]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "수성구립도서관"

            m_call = re.search(r"청구기호\s*:?\s*([^|\n]+?)(?=\s*등록번호|\s*소장|\s*대출|\s*자료|$)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            key = (book_title, book_author, lib_name, call_no)
            if key in seen_titles_auth:
                continue
            seen_titles_auth.add(key)

            book = BookInfo(region="대구광역시")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        final_count = max(total_count, len(books))
        return final_count, books


# 스크래퍼 등록
register_scraper("대구광역시립도서관통합포털", DaeguScraper, metro_name="대구광역시")
register_scraper("달서구립도서관", DaeguScraper, metro_name="대구광역시")
register_scraper("수성구립도서관", SuseongScraper, metro_name="대구광역시")
register_scraper("수성구도서관", SuseongScraper, metro_name="대구광역시")
register_scraper("수성도서관", SuseongScraper, metro_name="대구광역시")
register_scraper("대구광역시립수성도서관", SuseongScraper, metro_name="대구광역시")
register_scraper("대구수성도서관", SuseongScraper, metro_name="대구광역시")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {
    "대구광역시립도서관통합포털", "달서구립도서관", "수성구립도서관", "수성구도서관",
    "수성도서관", "대구광역시립수성도서관", "대구수성도서관"
}
for lib_name in METRO_MAP.get("대구광역시", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="대구광역시")
        register_scraper(lib_name, _Scraper, metro_name="대구광역시")
