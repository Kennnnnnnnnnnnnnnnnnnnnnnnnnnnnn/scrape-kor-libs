"""
화성시립도서관 스크래퍼
https://www.hscitylib.or.kr
- 전체 도서관을 대상으로 통합 검색합니다.
- 책 제목이 모두 영어이면 다국어/영어/다문화 자료실 도서를, 그렇지 않은 경우는 일반 자료실 도서를 필터링합니다.
"""
import re
import requests
import urllib3
from bs4 import BeautifulSoup

from .base import LibraryScraper, BookInfo
from .registry import register_scraper

# 화성시 도서관 서버 SSL 인증서 이슈 → 경고 억제
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def _is_all_english(text: str) -> bool:
    """책 제목에 한글이 없고 영문 알파벳이 포함되어 있으면 True"""
    has_hangul = bool(re.search(r'[가-힣ㄱ-ㅎㅏ-ㅣ]', text))
    has_alpha = bool(re.search(r'[a-zA-Z]', text))
    return has_alpha and not has_hangul


def _is_multilingual_room(location: str) -> bool:
    """다국어/다문화/영어 자료실인지 여부"""
    return any(k in location for k in ["다국어", "다문화", "영어"])


class HwaseongScraper(LibraryScraper):
    """화성시립도서관 도서 검색"""

    def __init__(self, region_name="화성시"):
        super().__init__(
            region_name=region_name,
            base_url="https://www.hscitylib.or.kr/intro/menu/10003/program/30001/searchResultList.do"
        )

    def search(self, title: str, author: str = "") -> tuple[int, list[BookInfo]]:
        if author:
            params = {
                "searchType": "DETAIL",
                "searchAdvTitle": title,
                "searchAdvAuthor": author,
                "searchArticle": "SCORE",
                "searchOrder": "ASC",
                "searchManageCode": "ALL",
                "searchDisplay": "100",
            }
        else:
            params = {
                "searchType": "SIMPLE",
                "searchKeyword": title,
                "searchArticle": "SCORE",
                "searchOrder": "ASC",
                "searchManageCode": "ALL",
                "searchDisplay": "100",
            }

        all_books = []
        raw_total_count = 0
        page = 1
        is_eng_query = _is_all_english(title)

        while True:
            params["currentPageNo"] = str(page)

            try:
                resp = requests.get(self.base_url, params=params, headers=self._headers, timeout=15, verify=False)
                resp.raise_for_status()
            except requests.RequestException as e:
                print(f"  [오류] 화성 도서관 접속 실패: {e}")
                return len(all_books), all_books

            soup = BeautifulSoup(resp.text, "html5lib")

            # 총 검색 건수 (첫 페이지에서만 읽기)
            if page == 1:
                total_cnt_tag = soup.select_one("#totalCnt")
                if not total_cnt_tag:
                    total_cnt_tag = soup.select_one(
                        "#searchForm > div:nth-of-type(2) > div > div:nth-of-type(1) > div > span"
                    )
                raw_total_count = int(total_cnt_tag.text.strip().replace(',', '')) if total_cnt_tag else 0
                if raw_total_count == 0:
                    return 0, []

            # 도서 목록 파싱
            book_items = soup.select("#bookList > div:nth-of-type(1) > ul:nth-of-type(1) > li")
            if not book_items:
                break

            path_data = "div:nth-of-type(1) > div:nth-of-type(2) > div:nth-of-type(1)"

            for item in book_items:
                book = BookInfo(region="경기도")

                title_tag = item.select_one(f"{path_data} > p > a")
                if title_tag:
                    book.title = title_tag.get("title", title_tag.text.strip())

                author_tag = item.select_one(f"{path_data} > ul > li:nth-of-type(1) > span:nth-of-type(1)")
                if author_tag:
                    book.author = author_tag.text.strip()

                dec_tag = item.select_one(f"{path_data} > ul > li:nth-of-type(3) > span:nth-of-type(1)")
                if dec_tag:
                    book.call_number = dec_tag.text.strip()

                sound_tag = item.select_one(f"{path_data} > ul > li:nth-of-type(3) > span:nth-of-type(2)")
                if sound_tag and "부록있음" in sound_tag.text:
                    book.has_audio = "O"

                loc_tag = item.select_one(f"{path_data} > ul > li:nth-of-type(4) > span")
                if loc_tag:
                    loc_text = loc_tag.text.strip()
                    book.location = loc_text
                    match = re.search(r'\[(.+?)\]', loc_text)
                    if match:
                        lib_base = match.group(1).strip()
                        book.library = lib_base if lib_base.endswith("도서관") else lib_base + "도서관"
                    else:
                        book.library = loc_text

                # 자료실 분기 필터링:
                # 책 제목이 모두 영어이면 다국어 자료실, 그렇지 않은 경우는 일반 자료실
                is_multi_room = _is_multilingual_room(book.location)
                if is_eng_query:
                    if is_multi_room:
                        all_books.append(book)
                else:
                    if not is_multi_room:
                        all_books.append(book)

            # 다음 페이지 필요 여부
            current_scraped_items_count = page * 100
            if current_scraped_items_count >= raw_total_count:
                break
            page += 1

        return len(all_books), all_books


# 레지스트리에 등록
register_scraper("화성시", HwaseongScraper, metro_name="경기도")
register_scraper("화성", HwaseongScraper, metro_name="경기도")
