"""
대전광역시 공공도서관 스크래퍼 모듈
한밭도서관, 유성구립도서관, 서구립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper
from .jnet import _fetch


class HanbatScraper(LibraryScraper):
    """대전 한밭도서관 스크래퍼 (www.daejeon.go.kr/hanbat/)"""
    def __init__(self):
        super().__init__(region_name="한밭도서관", base_url="https://www.daejeon.go.kr/hanbat/searchResult.do")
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
                    b = BookInfo(region="대전광역시")
                    b.title = btitle
                    b.library = "한밭도서관"
                    books.append(b)
            return len(books), books
        except Exception:
            return 0, []


class YuseongScraper(LibraryScraper):
    """대전 유성구립도서관 실시간 Jnet 기반 스크래퍼"""

    def __init__(self):
        super().__init__(
            region_name="유성구립도서관",
            base_url="https://lib.yuseong.go.kr/web/menu/10075/program/30005/searchResultList.do"
        )

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        params = {
            "vSrchText": query,
            "searchType": "SIMPLE",
            "vLmt2": "H0000015;H0000016;H0000018;H0000019;H0000020;H0000026;H0000028;H0000030;H0000031;H0000013;H0000033"
        }

        try:
            resp = _fetch(self.base_url, params, self._headers, use_ssl_adapter=True)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  [오류] 유성구립도서관 접속 실패: {e}")
            return 0, []

        soup = BeautifulSoup(resp.text, "html.parser")

        # 총 건수
        total_count = 0
        total_tag = soup.select_one(".result_screen strong.highlight") or soup.select_one("strong.highlight")
        if total_tag:
            try:
                total_count = int(re.sub(r'[^\d]', '', total_tag.text.strip()))
            except Exception:
                pass

        # 도서 목록
        book_items = soup.select("div.book-item")
        if total_count == 0:
            total_count = len(book_items)

        if not book_items:
            return 0, []

        books = []
        for item in book_items:
            book = BookInfo(region="대전광역시")

            title_a = item.select_one("a.bookName")
            if title_a:
                book.title = title_a.text.strip()
                if book.title.startswith("단행본"):
                    book.title = re.sub(r'^단행본\s*', '', book.title).strip()

            p_tags = item.select("div.bookInfo p")
            for p in p_tags:
                txt = p.text.strip()
                if "저 :" in txt or "저자:" in txt or "저자 :" in txt:
                    book.author = re.sub(r'^(?:저자?\s*:\s*|저\s*:\s*)', '', txt).strip()
                elif "청구호 :" in txt or "청구기호 :" in txt or "청구번호 :" in txt:
                    book.call_number = re.sub(r'^(?:청구기호?\s*:\s*|청구호?\s*:\s*|청구번호?\s*:\s*)', '', txt).strip()
                elif "소장 :" in txt or "소장처 :" in txt or "소장도서관 :" in txt:
                    loc = re.sub(r'^(?:소장?\s*:\s*|소장처?\s*:\s*)', '', txt).strip()
                    book.location = loc
                    book.library = loc + "도서관" if not loc.endswith("도서관") else loc

            if not book.library:
                book.library = "유성구립도서관"
            
            if "도서관도서관" in book.library:
                book.library = book.library.replace("도서관도서관", "도서관")

            if book.title:
                books.append(book)

        return total_count, books


# 스크래퍼 등록
register_scraper("유성구립도서관", YuseongScraper, metro_name="대전광역시")
register_scraper("한밭도서관", YuseongScraper, metro_name="대전광역시")
register_scraper("서구립도서관", YuseongScraper, metro_name="대전광역시")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"유성구립도서관", "한밭도서관", "서구립도서관"}
for lib_name in METRO_MAP.get("대전광역시", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="대전광역시")
        register_scraper(lib_name, _Scraper, metro_name="대전광역시")
