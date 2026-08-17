"""
울산광역시 공공도서관 스크래퍼 모듈
울산도서관, 북구립도서관, 울주군립도서관 등
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper, METRO_MAP
from .generic import GenericLibraryScraper


class UlsanScraper(LibraryScraper):
    """울산도서관 실시간 검색 스크래퍼 (POST 방식)"""

    def __init__(self):
        super().__init__(
            region_name="울산도서관",
            base_url="https://library.ulsan.go.kr/lib/lib/unit/search/localList.do"
        )

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        query = f"{title} {author}".strip() if author else title
        payload = {
            "searchword": query,
            "mId": "001001002000000000"
        }

        try:
            # POST 통신
            resp = requests.post(self.base_url, data=payload, headers=self._headers, timeout=15, verify=False)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  [오류] 울산도서관 접속 실패: {e}")
            return 0, []

        soup = BeautifulSoup(resp.text, "html.parser")

        # 총 건수
        total_count = 0
        total_tag = soup.select_one("div.all_count strong")
        if total_tag:
            try:
                total_count = int(re.sub(r'[^\d]', '', total_tag.text.strip()))
            except Exception:
                pass

        # 도서 목록
        book_items = soup.select("div.info_box")
        if total_count == 0:
            total_count = len(book_items)

        if not book_items:
            return 0, []

        books = []
        for item in book_items:
            book = BookInfo(region="울산광역시")

            # 1. 제목: div.book_title > div.tit
            title_div = item.select_one("div.book_title div.tit")
            if title_div:
                book.title = title_div.text.strip()

            # 2. 저자 / 출판사: div.book_title > ul > li
            info_lis = item.select("div.book_title ul li")
            if len(info_lis) >= 1:
                book.author = info_lis[0].text.strip()
            if len(info_lis) >= 2:
                book.publisher = info_lis[1].text.strip()

            # 3. 청구기호 / 소장처: div.book_data dl
            dls = item.select("div.book_data dl")
            for dl in dls:
                dt_txt = dl.find("dt").text.strip() if dl.find("dt") else ""
                dd_txt = dl.find("dd").text.strip() if dl.find("dd") else ""
                
                if "청구" in dt_txt or "기호" in dt_txt:
                    book.call_number = dd_txt
                elif "소장" in dt_txt or "처" in dt_txt or "도서관" in dt_txt:
                    loc = dd_txt
                    book.location = loc
                    book.library = loc + "도서관" if not loc.endswith("도서관") else loc

            if not book.library:
                book.library = "울산도서관"
            
            if "도서관도서관" in book.library:
                book.library = book.library.replace("도서관도서관", "도서관")

            if book.title:
                books.append(book)

        return total_count, books


# 스크래퍼 등록
register_scraper("울산도서관", UlsanScraper, metro_name="울산광역시")
register_scraper("북구립도서관", UlsanScraper, metro_name="울산광역시")
register_scraper("울주군립도서관", UlsanScraper, metro_name="울산광역시")

# 미구현 도서관 Generic 등록
REGISTERED_LIBS = {"울산도서관", "북구립도서관", "울주군립도서관"}
for lib_name in METRO_MAP.get("울산광역시", []):
    if lib_name not in REGISTERED_LIBS:
        class _Scraper(GenericLibraryScraper):
            def __init__(self, lname=lib_name):
                super().__init__(region_name=lname, metro_name="울산광역시")
        register_scraper(lib_name, _Scraper, metro_name="울산광역시")
