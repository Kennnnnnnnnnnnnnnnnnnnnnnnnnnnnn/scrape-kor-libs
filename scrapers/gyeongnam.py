"""
경상남도 공공도서관 스크래퍼 모듈
창원시립도서관, 김해시립도서관, 경상남도대표도서관, 진주시립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _SslAdapter


# ========================================================================
# 경남 김해시립도서관 (libbook.gimhae.go.kr)
# ========================================================================

class GimhaeScraper(LibraryScraper):
    """경남 김해시립도서관 스크래퍼 (libbook.gimhae.go.kr)"""
    def __init__(self):
        super().__init__(
            region_name="김해시립도서관",
            base_url="http://libbook.gimhae.go.kr:8080/search/list.do"
        )
        self._session = requests.Session()

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "searchKeyword": query,
            "title": query
        }
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.gimhae.go.kr/main.web'
        }

        try:
            r = self._session.get(self.base_url, params=params, headers=headers, timeout=12)
            r.raise_for_status()
        except Exception as e:
            print(f"  [오류] 김해시립도서관 검색 실패: {e}")
            return 0, []

        soup = BeautifulSoup(r.text, "html.parser")

        cnt_tag = soup.select_one("span.total, span.num, strong.count")
        total_count = 0
        if cnt_tag:
            m = re.search(r"\d+", cnt_tag.text.strip())
            if m:
                total_count = int(m.group(0))

        items = soup.select("ul.result_list > li, table tbody tr, div.search_list_box, li.search_item")
        books = []
        for item in items:
            tit_tag = item.select_one("a.title, td.title a, dt.tit a, span.title")
            if tit_tag:
                book_title = tit_tag.text.strip()
            else:
                txt_full = item.text.strip()
                lines = [l.strip() for l in txt_full.split("\n") if l.strip()]
                book_title = lines[0] if lines else ""

            if not book_title:
                continue

            txt = item.text.strip().replace("\n", " ")

            book_author = ""
            m_auth = re.search(r"저자\s*:?\s*([^\n]+?)(?=\s*발행|\s*출판|\s*소장|$)", txt)
            if m_auth:
                book_author = m_auth.group(1).strip()

            lib_name = "김해시립도서관"
            m_lib = re.search(r"\[([^\]]+도서관)\]", txt)
            if m_lib:
                lib_name = m_lib.group(1).strip()

            call_no = ""
            m_call = re.search(r"([A-Z]{0,3}\s*\d{3}[.\-][^\s]+)", txt)
            if m_call:
                call_no = m_call.group(1).strip()

            book = BookInfo(region="경상남도")
            book.title = book_title
            book.author = book_author
            book.library = lib_name
            book.call_number = call_no
            books.append(book)

        return total_count if total_count > 0 else len(books), books


# ========================================================================
# 경남 창원시립도서관 (lib.changwon.go.kr)
# ========================================================================

class ChangwonScraper(LibraryScraper):
    """경남 창원시립도서관 스크래퍼 (lib.changwon.go.kr - JSON API 연동)"""
    def __init__(self):
        super().__init__(
            region_name="창원시립도서관",
            base_url="https://lib.changwon.go.kr/book/data2.php"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.changwon.go.kr/book/search.php'
        }
        manage_codes = "MA,MB,MC,MD,ME,MG,MH,MJ,MK,MM,MN,MO,MP,PA,PB,PC,PD,PE,PF,PG,PH,PI,PJ,PK,PL,PM,PN,PO,PP,PQ,PR,PS,PT,PU,PV,PW,PX,PY,PZ,SA,SB,SC,SD,SE,SF,SG,SH,SI,SJ,SK,SL,SM,TA,TB,TC,TD,TE,TF,TG,TH,TI,TJ,TK,TL,TM,TN,TO,TP,TQ,TR,TS,TT,TU,TV,TW,TX,TY,TZ,UA,UB"

        all_books = []
        total_count = 0
        page = 1
        display_num = 100

        while True:
            params = {
                "search_txt": query,
                "manage_code": manage_codes,
                "lib_code": "cl",
                "search_type": "normal",
                "pageno": page,
                "display": display_num
            }

            try:
                r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
                r.raise_for_status()
                data = r.json()
            except Exception as e:
                print(f"  [오류] 창원시립도서관 검색 실패: {e}")
                return total_count, all_books

            api_resp = data.get("apiResponse", {})
            msg = api_resp.get("message", {})

            if not isinstance(msg, dict):
                break

            if page == 1:
                total_count = msg.get("totalCount", 0)

            book_list = msg.get("bookList", [])
            if not book_list:
                break

            for item in book_list:
                raw_title = item.get("originalTitle") or item.get("title", "")
                cleaned_title = re.sub(r'<[^>]+>', '', raw_title).strip()
                cleaned_title = re.sub(r'\s+', ' ', cleaned_title)

                raw_author = item.get("originalAuthor") or item.get("author", "")
                cleaned_author = re.sub(r'<[^>]+>', '', raw_author).strip()
                cleaned_author = re.sub(r'\s+', ' ', cleaned_author)

                lib_name = item.get("libName", "창원시립도서관").strip()
                if lib_name and not lib_name.endswith("도서관"):
                    lib_name += "도서관"

                location = item.get("shelfLocName", "").strip()
                call_no = item.get("callNo", "").strip()

                if cleaned_title:
                    book = BookInfo(region="경상남도")
                    book.title = cleaned_title
                    book.author = cleaned_author
                    book.library = lib_name
                    book.location = location
                    book.call_number = call_no
                    all_books.append(book)

            if total_count == 0:
                total_count = len(all_books)

            if len(all_books) >= total_count or len(book_list) < display_num:
                break

            page += 1

        return total_count if total_count > 0 else len(all_books), all_books


# ========================================================================
# 경남대표도서관 (lib.gyeongnam.go.kr)
# ========================================================================

class GyeongnamRepScraper(LibraryScraper):
    """경남대표도서관 스크래퍼 (lib.gyeongnam.go.kr - JSON API 연동)"""
    def __init__(self):
        super().__init__(
            region_name="경상남도대표도서관",
            base_url="https://lib.gyeongnam.go.kr/kdotapi/ksearchapi/bookandnonbooksearch"
        )
        self._session = requests.Session()
        self._session.mount('https://', _SslAdapter())

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        headers = {
            'User-Agent': self._headers['User-Agent'],
            'Referer': 'https://lib.gyeongnam.go.kr/'
        }

        all_books = []
        total_count = 0
        page = 1
        display_num = 100

        while True:
            params = {
                "manage_code": "MA",
                "search_type": "normal",
                "search_txt": query,
                "pageno": page,
                "display": display_num
            }

            try:
                r = self._session.get(self.base_url, params=params, headers=headers, timeout=12, verify=False)
                r.raise_for_status()
                data = r.json()
            except Exception as e:
                print(f"  [오류] 경남대표도서관 검색 실패: {e}")
                return total_count, all_books

            list_data = data.get("LIST_DATA", [])
            if not list_data:
                break

            if page == 1:
                total_count = list_data[0].get("SEARCH_COUNT", 0)

            book_items = list_data[1:] if len(list_data) > 1 else []
            if not book_items:
                break

            for item in book_items:
                raw_title = item.get("TITLE_INFO") or item.get("ORIGINAL_TITLE", "")
                cleaned_title = re.sub(r'<[^>]+>', '', raw_title).strip()
                cleaned_title = re.sub(r'\s+', ' ', cleaned_title)

                raw_author = item.get("AUTHOR", "")
                cleaned_author = re.sub(r'<[^>]+>', '', raw_author).strip()
                cleaned_author = re.sub(r'\s+', ' ', cleaned_author)

                lib_name = item.get("LIB_NAME", "경남대표도서관").strip()
                if lib_name and not lib_name.endswith("도서관"):
                    lib_name += "도서관"

                location = item.get("SHELF_LOC_NAME", "").strip()
                call_no = item.get("CALL_NO", "").strip()

                if cleaned_title:
                    book = BookInfo(region="경상남도")
                    book.title = cleaned_title
                    book.author = cleaned_author
                    book.library = lib_name
                    book.location = location
                    book.call_number = call_no
                    all_books.append(book)

            if total_count == 0:
                total_count = len(all_books)

            if len(all_books) >= total_count or len(book_items) < display_num:
                break

            page += 1

        return total_count if total_count > 0 else len(all_books), all_books


# ========================================================================
# 진주시립도서관 (lib.jinju.go.kr)
# ========================================================================

class JinjuScraper(LibraryScraper):
    """경남 진주시립도서관 스크래퍼"""
    def __init__(self):
        super().__init__(region_name="진주시립도서관", base_url="https://lib.jinju.go.kr/search/searchResult.do")
        self._session = requests.Session()

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        try:
            r = self._session.get(self.base_url, params={"searchKeyword": query, "searchType": "SIMPLE"}, timeout=12, verify=False)
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("div.book_dataInner, ul.result_list > li, table tbody tr, div.book_info, dl.bookDataWrap")
            books = []
            for item in items:
                tit = item.select_one("dt.tit a, a.tit, span.tit, a.title, td.title a")
                btitle = tit.text.strip() if tit else ""
                if btitle:
                    b = BookInfo(region="경상남도")
                    b.title = btitle
                    b.library = "진주시립도서관"
                    books.append(b)
            return len(books), books
        except Exception:
            return 0, []


# 스크래퍼 등록
register_scraper("김해시립도서관", GimhaeScraper, metro_name="경상남도")
register_scraper("창원시립도서관", ChangwonScraper, metro_name="경상남도")
register_scraper("창원시", ChangwonScraper, metro_name="경상남도")
register_scraper("경상남도대표도서관", GyeongnamRepScraper, metro_name="경상남도")
register_scraper("경남대표도서관", GyeongnamRepScraper, metro_name="경상남도")
register_scraper("진주시립도서관", JinjuScraper, metro_name="경상남도")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"김해시립도서관", "창원시립도서관", "창원시", "경상남도대표도서관", "경남대표도서관", "진주시립도서관"}
for lib_name in METRO_MAP.get("경상남도", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="경상남도")
        register_scraper(lib_name, _Scraper, metro_name="경상남도")
