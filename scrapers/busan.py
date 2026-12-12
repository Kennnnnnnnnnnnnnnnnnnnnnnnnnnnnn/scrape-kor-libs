"""
부산도서관 스크래퍼
https://library.busan.go.kr
"""
import re
import requests
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper


DISTRICT_LIB_CODES = {
    "해운대구": ["BD", "BR", "AT", "AC", "AZ", "AL"],
    "금정구": ["AP", "BY"],
    "사하구": ["AE", "BC", "CE"],
    "부산진구": ["AG", "AD", "BA", "BL", "CD", "CH"],
    "동래구": ["AN", "BK", "BP"],
    "남구": ["AQ", "JT", "CG"],
    "북구": ["AB", "BE", "AU", "BN", "CJ"],
    "기장군": ["AX", "BJ", "KP", "BZ", "CA", "CL", "CM", "BG"],
    "강서구": ["AR", "BM", "CI"],
    "연제구": ["AJ", "BH", "CC", "KN"],
    "수영구": ["AV", "AY", "AO"],
    "영도구": ["AM", "BB"],
    "중구": ["AK"],
    "서구": ["AA", "CK"],
    "동구": ["AS", "BT", "AH"],
    "사상구": ["BS", "AW", "CF"]
}


class BusanScraper(LibraryScraper):
    """부산도서관 및 부산 광역시 자치구/군 공공도서관 통합 스크래퍼"""

    def __init__(self, region_name="부산도서관"):
        super().__init__(
            region_name=region_name,
            base_url="https://library.busan.go.kr/portal/intro/search/index.do"
        )

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        search_kw = f"{title} {author}".strip() if author else title
        
        params = [
            ("menu_idx", "14"),
            ("title", search_kw),
            ("search_text", search_kw),
            ("booktype", "BOOKANDNONBOOK")
        ]

        # 해당 구/군에 속한 도서관 코드가 있으면 파라미터 추가
        codes = DISTRICT_LIB_CODES.get(self.region_name, [])
        for c in codes:
            params.append(("libraryCodes", c))

        try:
            resp = requests.get(self.base_url, params=params, headers=self._headers, timeout=15, verify=False)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  [오류] 부산도서관 접속 실패: {e}")
            return 0, []

        soup = BeautifulSoup(resp.content.decode("utf-8", errors="ignore"), "html.parser")

        # 총 건수 추출
        total_count = 0
        total_tag = soup.select_one(".result_total, .search-info, .search-result-text, div.search_result")
        if total_tag:
            m = re.search(r'(\d+)\s*건', total_tag.text)
            if m:
                total_count = int(m.group(1))

        book_items = soup.select("div.bif, ul.sect_lst > li")
        if not total_count:
            total_count = len(book_items)

        if total_count == 0:
            return 0, []

        books = []
        for item in book_items:
            book = BookInfo(region="부산광역시")
            book.library = self.region_name

            # 제목
            title_tag = item.select_one("a.book-title, dt.tit a, span.row_txt_tit a, div.ico a, a.tit")
            if title_tag:
                book.title = title_tag.text.strip()
            else:
                tit_span = item.select_one("span.row_txt_tit, dt.tit")
                if tit_span:
                    book.title = tit_span.text.replace("책제목 :", "").replace("책제목", "").strip()

            full_text = item.get_text(separator="\n", strip=True)

            # 1. 청구기호
            m_call = re.search(r"청구기호\s*[:|\s]*\n*([^\n|]+)", full_text)
            if m_call:
                call_val = m_call.group(1).strip(" |:")
                if call_val and call_val != ":":
                    book.call_number = call_val

            # 2. 저자
            m_author = re.search(r"저자\s*[:|\s]*\n*([^\n|]+)", full_text)
            if m_author:
                auth_val = m_author.group(1).strip(" |:")
                if auth_val and auth_val != ":":
                    book.author = auth_val

            # 3. 소장처 (도서관)
            p_info = item.select_one("p.book-status-info")
            txt_p = p_info.get_text(separator=" | ", strip=True) if p_info else full_text
            m_lib = re.search(r"소장처\s*\|\s*:?\s*\|\s*([^|\n]+?)(?=\s*\||\s*자료실|\s*자료|$)", txt_p) or re.search(r"소장처\s*:?\s*([^|\n]+?)(?=\s*\||\s*자료실|\s*자료|$)", txt_p)
            if m_lib:
                lib_raw = m_lib.group(1).strip(" |:")
                if lib_raw and lib_raw != ":":
                    book.library = lib_raw if "도서관" in lib_raw else lib_raw + "도서관"

            # 4. 자료실
            m_loc = re.search(r"자료실\s*:?\s*(.*?)(?=\s*\||\s*자료|$)", txt_p) or re.search(r"자료실\s*[:|\s]*\n*([^\n|]+)", full_text)
            if m_loc:
                book.location = m_loc.group(1).strip(" |:")

            books.append(book)

        return total_count, books


# 부산광역시 16개 자치구/군 및 주요 도서관 등록
BUSAN_TARGETS = [
    "부산도서관", "부산광역시립시민도서관", "해운대구립도서관", "해운대도서관", "해운대인문학도서관", "금정구립도서관", "사하구립도서관",
    "중구", "서구", "동구", "영도구", "부산진구", "동래구", "남구", "북구",
    "해운대구", "기장군", "사하구", "금정구", "강서구", "연제구", "수영구", "사상구"
]

for target_name in set(BUSAN_TARGETS):
    register_scraper(target_name, BusanScraper, metro_name="부산광역시")


class GupoScraper(LibraryScraper):
    """부산광역시립구포도서관 전용 스크래퍼 (home.pen.go.kr/gupolib)"""

    LIST_URL = "https://home.pen.go.kr/gupolib/library/searchList.do?mi=13311"
    AJAX_URL = "https://home.pen.go.kr/gupolib/library/searchListAjax.do"

    def __init__(self, region_name="구포도서관"):
        super().__init__(
            region_name=region_name,
            base_url=self.LIST_URL
        )

    @staticmethod
    def _parse_book_item(item) -> BookInfo | None:
        """검색 결과 li 항목 하나를 BookInfo로 변환합니다."""
        dl = item.select_one("dl")
        if not dl:
            return None

        title_text = ""
        author_text = ""
        for dt in dl.select("dt"):
            dd = dt.find_next_sibling("dd")
            if not dd:
                continue
            label = dt.get_text(strip=True)
            val = re.sub(r"\s+", " ", dd.get_text(" ", strip=True)).strip()
            if label == "제목":
                title_text = val
            elif label == "저자":
                author_text = val

        if not title_text:
            return None

        info_map = {}
        for li in item.select("ul.info_list > li"):
            key_tag = li.select_one("strong")
            val_tag = li.select_one("p")
            if key_tag and val_tag:
                info_map[key_tag.get_text(strip=True)] = re.sub(
                    r"\s+", " ", val_tag.get_text(" ", strip=True)
                ).strip()

        book = BookInfo(region="부산광역시")
        book.title = title_text
        book.author = author_text
        book.call_number = info_map.get("청구기호", "")
        book.library = info_map.get("소장도서관", "") or "구포도서관"
        book.location = info_map.get("소장위치", "")
        if "부록있음" in info_map.get("부록여부", ""):
            book.has_audio = "O"
        return book

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        session = requests.Session()
        try:
            init_resp = session.get(self.LIST_URL, headers=self._headers, timeout=15)
            init_resp.raise_for_status()
            init_soup = BeautifulSoup(init_resp.text, "html.parser")
            token_tag = init_soup.select_one("#libSearchForm input[name=csrfToken]")
            csrf_token = token_tag.get("value", "") if token_tag else ""
        except requests.RequestException as e:
            print(f"  [오류] 구포도서관 초기 페이지 접속 실패: {e}")
            session.close()
            return 0, []

        ajax_headers = self._headers.copy()
        ajax_headers["Referer"] = self.LIST_URL
        ajax_headers["X-Requested-With"] = "XMLHttpRequest"

        all_books = []
        total_count = 0
        total_page = 1
        page = 1

        try:
            while page <= total_page:
                payload = {
                    "csrfToken": csrf_token,
                    "manageCode": "AB",
                    "pageNo": str(page),
                    "subType": "",
                    "searchType": "search_title",
                    "searchText": title,
                    "searchAuthor": "search_author",
                    "searchAuthorTxt": author,
                    "orderByItem": "",
                    "orderBy": "ASC",
                    "bookType": "booksearch",
                    "searchShelf": "",
                    "searchIsbnIssn": "",
                    "subjectCode": "",
                    "searchYearStart": "",
                    "searchYearEnd": "",
                    "display": "50",
                }
                resp = session.post(self.AJAX_URL, data=payload, headers=ajax_headers, timeout=15)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")

                if page == 1:
                    total_tag = soup.select_one("#totalCount")
                    if total_tag and total_tag.text.strip().isdigit():
                        total_count = int(total_tag.text.strip())
                    page_tag = soup.select_one("#totalPage")
                    if page_tag and page_tag.text.strip().isdigit():
                        total_page = max(1, int(page_tag.text.strip()))
                    if total_count == 0:
                        return 0, []

                items = soup.select("ul.bbs_book > li")
                if not items:
                    break

                page_added = 0
                for item in items:
                    book = self._parse_book_item(item)
                    if book is not None:
                        all_books.append(book)
                        page_added += 1

                if page_added == 0:
                    break
                page += 1
        except requests.RequestException as e:
            print(f"  [오류] 구포도서관 검색 요청 실패: {e}")
            return len(all_books), all_books
        finally:
            session.close()

        return total_count or len(all_books), all_books


register_scraper("구포도서관", GupoScraper, metro_name="부산광역시")
register_scraper("부산광역시립구포도서관", GupoScraper, metro_name="부산광역시")


