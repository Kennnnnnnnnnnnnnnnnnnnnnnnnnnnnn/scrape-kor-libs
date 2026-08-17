"""
전북특별자치도 공공도서관 스크래퍼 모듈
전주시립도서관, 전북도서관, 군산시립도서관, 익산시립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


# ========================================================================
# 전북 전주시립도서관 (lib.jeonju.go.kr)
# ========================================================================

class JeonjuScraper(LibraryScraper):
    """전북 전주시립도서관 스크래퍼 (lib.jeonju.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="전주시립도서관",
            base_url="https://lib.jeonju.go.kr/index.jeonju"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "menuCd": "DOM_000000101001001000",
            "book_type": "BOOK",
            "search_txt": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.jeonju.go.kr/index.jeonju'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 전주시립도서관 검색 실패: {e}")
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

            book = BookInfo(region="전북특별자치도")
            book.title = book_title
            book.author = book_author
            book.library = "전주시립도서관"
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 전북 군산시립도서관 (lib.gunsan.go.kr - JNET 연동)
# ========================================================================

class GunsanScraper(LibraryScraper):
    """전북 군산시립도서관 스크래퍼 (lib.gunsan.go.kr - JNET)"""
    def __init__(self):
        super().__init__(
            region_name="군산시립도서관",
            base_url="https://lib.gunsan.go.kr/web/menu/10003/program/30001/searchResultList.do"
        )
        self._session = requests.Session()

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        payload = {
            "searchType": "SIMPLE",
            "searchCategory": "ALL",
            "searchKey": "ALL",
            "searchLibrary": "ALL",
            "searchKeyword": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.gunsan.go.kr/web/index.do'
        }

        try:
            r = self._session.get(self.base_url, params=payload, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 군산시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")

        cnt_tag = soup.select_one("span.themeFC, b.themeFC, strong.themeFC")
        total_count = 0
        if cnt_tag:
            m = re.search(r"\d+", cnt_tag.text.strip())
            if m:
                total_count = int(m.group(0))

        items = soup.select("div.book_dataInner")
        books = []
        for item in items:
            tit_tag = item.select_one("dt.tit a, a.tit, span.tit")
            if tit_tag:
                book_title = tit_tag.text.strip()
            else:
                txt_full = item.text.strip()
                m_tit = re.search(r"단행본\s+([^\n\r]+)", txt_full)
                book_title = m_tit.group(1).strip() if m_tit else ""

            if not book_title:
                continue

            txt = item.text.strip().replace("\n", " ")

            book_author = ""
            m_auth = re.search(r"저자\s*:?\s*([^\n]+?)(?=\s*발행|\s*출판|\s*소장|$)", txt)
            if m_auth:
                book_author = m_auth.group(1).strip()

            lib_name = "군산시립도서관"
            m_lib = re.search(r"\[([^\]]+)\]", txt)
            if m_lib:
                raw_lib = m_lib.group(1).strip()
                if raw_lib == "공":
                    lib_name = "군산시립도서관"
                else:
                    lib_name = raw_lib if raw_lib.endswith("도서관") or "자료실" in raw_lib else raw_lib + "도서관"

            call_no = ""
            m_call = re.search(r"([A-Z]{0,3}\s*\d{3}[.\-][^\s]+)", txt)
            if m_call:
                call_no = m_call.group(1).strip()

            book = BookInfo(region="전북특별자치도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 전북 익산시립도서관 (lib.iksan.go.kr)
# ========================================================================

class IksanScraper(LibraryScraper):
    """전북 익산시립도서관 스크래퍼 (lib.iksan.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="익산시립도서관",
            base_url="https://lib.iksan.go.kr/search/searchResult.do"
        )
        self._session = requests.Session()

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        payload = {"searchKeyword": query, "searchType": "SIMPLE"}
        headers = {'User-Agent': self._headers['User-Agent'], 'Referer': 'https://lib.iksan.go.kr/'}

        try:
            r = self._session.get(self.base_url, params=payload, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        cnt_tag = soup.select_one("span.themeFC, b.themeFC, strong.themeFC")
        total_count = int(re.search(r"\d+", cnt_tag.text.strip()).group(0)) if cnt_tag and re.search(r"\d+", cnt_tag.text.strip()) else 0

        items = soup.select("div.book_dataInner, ul.result_list > li, table tbody tr")
        books = []
        for item in items:
            tit_tag = item.select_one("dt.tit a, a.tit, span.tit")
            book_title = tit_tag.text.strip() if tit_tag else ""
            if not book_title:
                continue

            txt = item.text.strip().replace("\n", " ")
            m_auth = re.search(r"저자\s*:?\s*([^\n]+?)(?=\s*발행|\s*출판|\s*소장|$)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"\[([^\]]+도서관)\]", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "익산시립도서관"

            m_call = re.search(r"([A-Z]{0,3}\s*\d{3}[.\-][^\s]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            book = BookInfo(region="전북특별자치도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# 스크래퍼 등록
register_scraper("전주시립도서관", JeonjuScraper, metro_name="전북특별자치도")
register_scraper("전북도서관", JeonjuScraper, metro_name="전북특별자치도")
register_scraper("군산시립도서관", GunsanScraper, metro_name="전북특별자치도")
register_scraper("익산시립도서관", IksanScraper, metro_name="전북특별자치도")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"전주시립도서관", "전북도서관", "군산시립도서관", "익산시립도서관"}
for lib_name in METRO_MAP.get("전북특별자치도", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="전북특별자치도")
        register_scraper(lib_name, _Scraper, metro_name="전북특별자치도")
