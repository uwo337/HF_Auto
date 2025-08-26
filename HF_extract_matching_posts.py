import re
import time
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from HF_rollover import title_matches_target_dates

# ENT 검증 모듈 import
from HF_ent_verifier import check_ent_post_completion


def extract_matching_posts(driver, bbs_url, target_name, start_number=0, existing_entries=None):
    """
    크롬 드라이버를 사용하여 게시판에서 특정 문자열이 포함된 게시물을 추출하는 함수
    업데이트: 제목 기반 중복 체크로 수정 (URL 무시) + 글로벌 중복 체크 추가
    
    Args:
        driver: 사용하는 크롬 드라이버 객체
        bbs_url (str): target 게시판 URL
        target_name (str): 검출 기준이 되는 문자열
        start_number (int): 시작 번호 (이 번호보다 큰 게시물만 추출)
        existing_entries (list): 기존 게시물 목록 (글로벌 중복 체크용)
    
    Returns:
        list: [[매칭된 게시물제목, 해당 게시물의 실제 url], ...] 형태의 리스트
    """
    
    try:
        # 1. 게시판 페이지 로드
        print(f"🌐 게시판 페이지 로딩: {bbs_url}")
        if start_number > 0:
            print(f"🔢 시작번호 {start_number}보다 큰 게시물만 추출")
        driver.get(bbs_url)
        
        # 페이지 로딩 대기
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        # 추가 로딩 시간 (동적 콘텐츠 대기)
        time.sleep(2)
        
        # 2. 페이지 소스 가져오기
        html_content = driver.page_source
        
        # 3. BeautifulSoup으로 파싱
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 4. 결과를 저장할 리스트
        result_posts = []
        
        # 5. 게시물 테이블 행들 찾기 - 실제 게시물 번호가 있는 행들만
        post_rows = []
        
        # b_num 클래스를 가진 font 태그가 있는 tr 찾기
        b_num_fonts = soup.find_all('font', class_='b_num')
        
        for font in b_num_fonts:
            try:
                # 게시물 번호 추출
                post_number_str = font.get_text().strip()
                if post_number_str.isdigit():
                    post_number = int(post_number_str)
                    
                    # 시작번호 체크 (시작번호보다 큰 게시물만 처리)
                    if start_number > 0 and post_number <= start_number:
                        print(f"⏭️ 건너뛰기 (번호 {post_number} <= {start_number})")
                        continue
                    
                    # 해당 번호가 있는 tr 태그 찾기
                    tr_element = font.find_parent('tr')
                    if tr_element:
                        post_rows.append((post_number, tr_element))
                        
            except (ValueError, AttributeError) as e:
                continue
        
        print(f"🔍 총 {len(post_rows)}개의 게시물 발견 (번호 {start_number} 초과)")
        print(f"🎯 '{target_name}' 포함 + 업로드 완료 게시물 검색 중...")
        print("📋 필터링 조건:")
        print("   - ❌ nofile_icon.gif (제목 앞): 미완성")
        print("   - ❌ uploading_icon.gif (어디든): 업로드 중")
        print("   - ❌ '화질별 모음' 포함: 제외 대상")
        print("   - 🔍 '-ENT' 포함: 심화 검증 수행")
        print("   - 🔄 중복 체크: 제목만 비교 (URL 무시)")
        print("   - ✅ 조건 통과: 추출 대상")
        
        # 번호 순으로 정렬 (높은 번호부터)
        post_rows.sort(key=lambda x: x[0], reverse=True)
        
        for post_number, tr_element in post_rows:
            try:
                # ===== 업로드 상태 확인 =====
                # 1. 제목 앞쪽의 nofile_icon.gif 확인
                title_area_nofile = tr_element.find_all('img', src=re.compile(r'nofile_icon\.gif'))
                
                # 2. uploading_icon.gif 확인 (제목 앞 또는 사이즈 뒤)
                uploading_icons = tr_element.find_all('img', src=re.compile(r'uploading_icon\.gif'))
                
                upload_in_progress = False
                
                # 제목 앞에 nofile_icon.gif가 있으면 미완성
                if title_area_nofile:
                    upload_in_progress = True
                    print(f"⏸️ 게시물 {post_number}: 업로드 미완성으로 건너뛰기 (nofile_icon.gif)")
                
                # uploading_icon.gif가 어디든 있으면 업로드 중
                elif uploading_icons:
                    upload_in_progress = True
                    print(f"⏸️ 게시물 {post_number}: 업로드 진행중으로 건너뛰기 (uploading_icon.gif)")
                
                else:
                    # file_icon.gif가 있고 uploading_icon.gif가 없으면 업로드 완료
                    file_icons = tr_element.find_all('img', src=re.compile(r'file_icon\.gif'))
                    if file_icons:
                        print(f"✅ 게시물 {post_number}: 업로드 완료 확인 (file_icon.gif)")
                    else:
                        upload_in_progress = True
                        print(f"⏸️ 게시물 {post_number}: 파일 아이콘 없음으로 건너뛰기")
                
                # 업로드가 완료되지 않은 게시물은 건너뛰기
                if upload_in_progress:
                    continue
                
                print(f"✅ 게시물 {post_number}: 업로드 완료 확인 - 처리 진행")
                
                # ===== 제목 링크 처리 =====
                title_links = tr_element.find_all('a', href=re.compile(r'javascript:upTopUrl'))
                
                for link in title_links:
                    try:
                        # 제목 추출
                        title = None
                        
                        # title 속성에서 추출
                        title = link.get('title', '').strip()
                        
                        # 링크 텍스트에서 추출 (백업)
                        if not title:
                            title = link.get_text().strip()
                        
                        # font 태그 안의 텍스트 (백업)
                        if not title:
                            font_element = link.find('font')
                            if font_element:
                                title = font_element.get_text().strip()
                        
                        if not title:
                            continue
                        
                        # 제목에서 불필요한 공백 및 특수문자 정리
                        title = re.sub(r'\s+', ' ', title).strip()
                        
                        # ===== 키워드 매칭 확인 (롤오버 반영) =====
                        # 기존: if target_name in title:
                        # 변경: 다음날 정오 이전에는 ['기준일','다음날'] 둘 다 매칭 허용
                        if not title_matches_target_dates(title, target_name, rollover_until_hour=12):
                            continue
                        
                        # A. 화질별 모음 필터링 (새로운 기능)
                        if "화질별 모음" in title:
                            print(f"⏭️ 화질별 모음 게시물 건너뛰기: {title}")
                            continue
                        
                        print(f"✅ 키워드 매칭 (번호 {post_number}): {title}")
                        
                        # URL 추출
                        href = link.get('href', '')
                        actual_url = ""
                        
                        if href.startswith('javascript:upTopUrl'):
                            # JavaScript에서 URL 파라미터 추출
                            url_match = re.search(r'upTopUrl\("([^"]+)"\)', href)
                            if url_match:
                                relative_url = url_match.group(1)
                                
                                # 실제 URL 구성
                                if '?' in bbs_url:
                                    base_url = bbs_url.split('?')[0]
                                else:
                                    base_url = bbs_url.rsplit('/', 1)[0] + '/bbs.php' if bbs_url.startswith('http') else "http://bbs.hanindisk.com/club/basic/bbs.php"
                                
                                actual_url = f"{base_url}{relative_url}"
                        
                        if actual_url and len(title) > 3:
                            # 🔥 새로운 글로벌 중복 체크 (ENT 검증 전에 수행)
                            title_normalized = title.strip().lower()
                            is_global_duplicate = False
                            
                            if existing_entries:
                                for entry in existing_entries:
                                    existing_title = entry.get('title', '').strip().lower()
                                    if existing_title == title_normalized:
                                        is_global_duplicate = True
                                        print(f"🔄 글로벌 중복 게시물 건너뛰기 (ENT 검증 생략): {title}")
                                        break
                            
                            # 글로벌 중복이면 ENT 검증 없이 바로 건너뛰기
                            if is_global_duplicate:
                                continue
                            
                            # B. ENT 게시물 심화 검증 (글로벌 중복 체크 후에 수행)
                            if "-ENT" in title:
                                print(f"🎬 ENT 게시물 발견, 심화 검증 시작: {title}")
                                
                                # 상세 페이지 방문하여 검증
                                verification_result = check_ent_post_completion(driver, actual_url, title)
                                
                                # 검증 결과에 따라 처리
                                if verification_result and verification_result['is_complete']:
                                    print(f"✅ ENT 검증 통과, 추가 진행: {title}")
                                    # 로컬 중복 제거: 제목만 비교 (URL 무시)
                                    if not any(post[0].strip().lower() == title.strip().lower() for post in result_posts):
                                        result_posts.append([title, actual_url])
                                        print(f"🆕 ENT 게시물 추가됨: {title}")
                                else:
                                    if verification_result:
                                        missing = ', '.join(verification_result.get('missing_qualities', []))
                                        incomplete = ', '.join(verification_result.get('incomplete_files', []))
                                        reason_parts = []
                                        if missing:
                                            reason_parts.append(f"누락:{missing}")
                                        if incomplete:
                                            reason_parts.append(f"미완료:{incomplete}")
                                        reason = ' '.join(reason_parts) if reason_parts else "검증실패"
                                        print(f"❌ ENT 검증 실패, 건너뛰기: {title} ({reason})")
                                    else:
                                        print(f"❌ ENT 검증 오류, 건너뛰기: {title}")
                            
                            else:
                                # C. 일반 게시물 처리 (기존 로직 유지)
                                # 로컬 중복 제거: 제목만 비교 (URL 무시)
                                if not any(post[0].strip().lower() == title.strip().lower() for post in result_posts):
                                    result_posts.append([title, actual_url])
                                    print(f"🆕 일반 게시물 추가됨: {title}")
                                else:
                                    print(f"🔄 로컬 중복 게시물 건너뛰기 (제목 일치): {title}")
                            
                            break  # 같은 tr에서 여러 링크 중 첫 번째만 사용
                        
                    except Exception as e:
                        print(f"⚠️ 링크 처리 중 오류: {e}")
                        continue
                
            except Exception as e:
                print(f"⚠️ 게시물 처리 중 오류: {e}")
                continue
        
        print(f"🎉 총 {len(result_posts)}개의 매칭 게시물 발견 (조건: 업로드완료 + 화질별모음제외 + ENT검증통과 + 제목기반중복제거 + 글로벌중복제거)")
        return result_posts
        
    except Exception as e:
        print(f"❌ 오류 발생: {str(e)}")
        return []


def extract_matching_posts_multiple_pages(driver, bbs_url, target_name, max_pages=3):
    """
    여러 페이지에서 매칭 게시물을 추출하는 확장 함수
    
    Args:
        driver: 크롬 드라이버 객체
        bbs_url (str): 게시판 URL
        target_name (str): 검색할 문자열
        max_pages (int): 최대 검색 페이지 수
    
    Returns:
        list: [[제목, URL], ...] 형태의 리스트
    """
    
    all_posts = []
    
    for page in range(max_pages):
        print(f"\n📄 페이지 {page + 1} 검색 중...")
        
        # 페이지별 URL 생성 (start 파라미터 조정)
        if '?' in bbs_url:
            page_url = f"{bbs_url}&start={page * 30}"
        else:
            page_url = f"{bbs_url}?start={page * 30}"
        
        # 해당 페이지에서 게시물 추출
        page_posts = extract_matching_posts(driver, page_url, target_name)
        
        if not page_posts:
            print(f"❌ 페이지 {page + 1}에서 매칭 게시물 없음")
            if page == 0:  # 첫 페이지에서도 없으면 중단
                break
            continue
        
        all_posts.extend(page_posts)
        print(f"📊 페이지 {page + 1}: {len(page_posts)}개 추가 (총 {len(all_posts)}개)")
        
        # 페이지 간 간격
        time.sleep(1)
    
    return all_posts


def save_results(posts, filename="extracted_posts.txt"):
    """결과를 파일로 저장하는 헬퍼 함수"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"=== 추출된 게시물 목록 ({len(posts)}개) ===\n\n")
            
            for i, (title, url) in enumerate(posts, 1):
                f.write(f"{i:2d}. {title}\n")
                f.write(f"    URL: {url}\n")
                f.write("-" * 80 + "\n")
        
        print(f"💾 결과가 '{filename}' 파일로 저장되었습니다.")
        
    except Exception as e:
        print(f"❌ 파일 저장 실패: {str(e)}")


def print_results(posts):
    """결과를 콘솔에 출력하는 헬퍼 함수"""
    if not posts:
        print("❌ 매칭된 게시물이 없습니다.")
        return
    
    print(f"\n📋 추출 결과 ({len(posts)}개):")
    print("=" * 100)
    
    for i, (title, url) in enumerate(posts, 1):
        print(f"{i:2d}. {title}")
        print(f"    URL: {url}")
        print()
