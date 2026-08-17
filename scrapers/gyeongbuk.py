"""
경상북도 공공도서관 스크래퍼 모듈
구미시립도서관, 포항시립도서관, 경주시립도서관, 경상북도교육청대표도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


# ========================================================================
# 경북 구미시립도서관 (lib.gumi.go.kr)
# ========================================================================

class GumiScraper(LibraryScraper):
    """경북 구미시립도서관 스크래퍼 (lib.gumi.go.kr - DLS 연동)"""
    def __init__(self):
        super().__init__(
            region_name="구미시립도서관",
            base_url="https://lib.gumi.go.kr/dls_lt/index.php"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "mod": "wdDataSearch",
            "act": "searchResultList",
            "searchItem": "total",
            "searchWord": query,
            "manageCode": ""
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.gumi.go.kr/page.do?mid=7'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 구미시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*권', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.select("div.item, div.search_box, li.search_item, div.list_item, div.result_item")
        if not items:
            items = [el.parent for el in soup.select(".ico") if el.parent]

        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            tit_tag = item.select_one(".ico, .title, dt, a")
            book_title = tit_tag.text.strip() if tit_tag else ""
            book_title = re.sub(r'^\s*도서\s*', '', book_title).strip()

            if not book_title:
                lines = [l.strip() for l in item.text.split("\n") if l.strip()]
                book_title = lines[0] if lines else ""

            if not book_title:
                continue

            m_auth = re.search(r"저자\s*:?\s*([^|]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_call = re.search(r"청구기호\s*:?\s*([^\s|]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            m_loc = re.search(r"자료실\s*:?\s*([^\s대출]+)", txt)
            location = m_loc.group(1).strip() if m_loc else ""

            m_lib = re.search(r"\[([^\]]+)\]", location)
            lib_name = m_lib.group(1).strip() + "도서관" if m_lib else "구미시립도서관"

            book = BookInfo(region="경상북도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.location = location
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 경북 포항시립도서관 (phlib.pohang.go.kr)
# ========================================================================

class PohangScraper(LibraryScraper):
    """경북 포항시립도서관 스크래퍼 (phlib.pohang.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="포항시립도서관",
            base_url="https://phlib.pohang.go.kr/phlib/intro/search/index.do"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "menu_idx": "297",
            "search_type2": "ALL",
            "LibraryCodes": "GuALL,MD,MA,MB,MC,ME,MF,PM,MH,MI,MJ,DongALL,NA,NB,NC,ND,NF,NG,NH,NE,NJ,NK,NL,NM,NN,NP,NQ,NS,NU,NV,NW,NY,NZ,PC,PD,PE,PG,PH,PI,PJ,PK,PL,PN,PQ,ZZ,PS,PT,PU,PB,PV,PR",
            "booktype": "BOOK",
            "search_text": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://phlib.pohang.go.kr/phlib/index.do'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 포항시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        total_count = 0
        m = re.search(r'총\s*(\d+)\s*건', soup.text)
        if m:
            total_count = int(m.group(1))

        items = soup.select("div.bif, div.book_info, ul.result_list > li, table tbody tr")
        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            tit_tag = item.select_one("dt.tit, a.title, .tit, a")
            book_title = tit_tag.text.strip() if tit_tag else ""

            if not book_title:
                continue

            m_auth = re.search(r"저자\s*:?\s*([^|]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"소장도서관\s*:?\s*([^|]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "포항시립도서관"

            m_loc = re.search(r"소장위치\s*:?\s*([^|]+)", txt)
            location = m_loc.group(1).strip() if m_loc else ""

            m_call = re.search(r"청구기호\s*:?\s*([^|]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            book = BookInfo(region="경상북도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.location = location
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 경북 경주시립도서관 (library.gyeongju.go.kr)
# ========================================================================

class GyeongjuScraper(LibraryScraper):
    """경북 경주시립도서관 스크래퍼 (library.gyeongju.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="경주시립도서관",
            base_url="https://library.gyeongju.go.kr/"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "page_id": "search_booklist",
            "mode": "tBookList",
            "collection": "tot_book",
            "search_field1": "IAL",
            "search_txt": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://library.gyeongju.go.kr/'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 경주시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("div.bif")
        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            lines = [l.strip() for l in item.text.split("\n") if l.strip()]
            book_title = lines[0] if lines else ""

            m_auth = re.search(r"저자\s*:\s*([^출판사|발행년도|청구기호|소장도서관|자료실|대출상태]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"소장도서관\s*:\s*([^\s]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "경주시립도서관"

            m_loc = re.search(r"자료실\s*:\s*([^\s대출]+)", txt)
            location = m_loc.group(1).strip() if m_loc else ""

            m_call = re.search(r"청구기호\s*:\s*([^\s소장]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            book = BookInfo(region="경상북도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.location = location
            book.call_number = call_no
            books.append(book)

        return len(books), books


# ========================================================================
# 경상북도교육청 대표도서관 (gbelib.kr)
# ========================================================================

class GyeongbukEduScraper(LibraryScraper):
    """경상북도교육청 대표도서관 스크래퍼 (gbelib.kr)"""
    def __init__(self):
        super().__init__(
            region_name="경상북도교육청대표도서관",
            base_url="https://www.gbelib.kr/gbelib/intro/search/index.do"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "menu_idx": "93",
            "search_type2": "ALL",
            "booktype": "BOOK",
            "search_text": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://www.gbelib.kr/gbelib/index.do'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 경상북도교육청도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("div.bif")
        books = []
        for item in items:
            txt = item.text.strip().replace("\n", " ")
            lines = [l.strip() for l in item.text.split("\n") if l.strip()]
            book_title = lines[0] if lines else ""

            m_auth = re.search(r"저자:\s*([^|]+)", txt)
            book_author = m_auth.group(1).strip() if m_auth else ""

            m_lib = re.search(r"자료이용하는 곳:\s*([^|]+)", txt)
            lib_name = m_lib.group(1).strip() if m_lib else "경상북도교육청도서관"

            m_call = re.search(r"청구기호:\s*([^\s관심]+)", txt)
            call_no = m_call.group(1).strip() if m_call else ""

            book = BookInfo(region="경상북도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        return len(books), books


# 스크래퍼 등록
register_scraper("구미시립도서관", GumiScraper, metro_name="경상북도")
register_scraper("구미시", GumiScraper, metro_name="경상북도")
register_scraper("포항시립도서관", PohangScraper, metro_name="경상북도")
register_scraper("포항시", PohangScraper, metro_name="경상북도")
register_scraper("경주시립도서관", GyeongjuScraper, metro_name="경상북도")
register_scraper("경주시", GyeongjuScraper, metro_name="경상북도")
register_scraper("경상북도교육청대표도서관", GyeongbukEduScraper, metro_name="경상북도")
register_scraper("경북교육청도서관", GyeongbukEduScraper, metro_name="경상북도")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {
    "구미시립도서관", "구미시", "포항시립도서관", "포항시",
    "경주시립도서관", "경주시", "경상북도교육청대표도서관", "경북교육청도서관"
}
for lib_name in METRO_MAP.get("경상북도", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="경상북도")
        register_scraper(lib_name, _Scraper, metro_name="경상북도")
