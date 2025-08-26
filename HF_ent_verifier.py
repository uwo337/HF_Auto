"""
HF_ent_verifier.py - ENT 게시물 검증 전용 모듈
-ENT가 포함된 게시물의 450P, 720P 파일 업로드 완료 여부를 검증하는 모듈
"""

import time
import re
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def extract_show_name_from_title(title):
    """
    게시물 제목에서 작품명 추출
    
    Args:
        title (str): 게시물 제목 (예: "[tvN] 핸썸가이즈.E32.250717.HDTV.360P/450P/720P-ENT")
        
    Returns:
        str: 작품명 (예: "핸썸가이즈.E32.250717")
    """
    try:
        # 1. "-ENT" 제거
        base_title = title.replace("-ENT", "").strip()
        
        # 2. 화질 부분 제거 (360P/450P/720P 패턴)
        pattern = r'\.(?:360P|450P|720P)(?:/\d+P)*'
        show_name = re.sub(pattern, '', base_title)
        
        # 3. 방송사 태그 제거 (선택사항)
        show_name = re.sub(r'^\[[^\]]+\]\s*', '', show_name)
        
        # 4. HDTV 등 불필요한 태그 제거
        show_name = re.sub(r'\.HDTV.*$', '', show_name)
        
        return show_name.strip()
        
    except Exception as e:
        print(f"❌ 작품명 추출 실패: {e}")
        return title

def find_file_table_rows(soup):
    """
    파일 목록이 있는 테이블 행들 찾기
    
    Args:
        soup: BeautifulSoup 객체
        
    Returns:
        list: 파일 정보가 있는 tr 요소들의 리스트
    """
    try:
        # 방법 1: mmsv_trans_file 체크박스가 있는 행들
        file_inputs = soup.find_all('input', {'name': 'mmsv_trans_file'})
        file_rows = []
        
        for input_elem in file_inputs:
            tr_element = input_elem.find_parent('tr')
            if tr_element:
                file_rows.append(tr_element)
        
        # 방법 2: onmouseover 속성이 있는 tr (백업)
        if not file_rows:
            file_rows = soup.find_all('tr', {'onmouseover': True})
            # 파일 관련 행만 필터링
            file_rows = [row for row in file_rows if row.find('input', {'name': 'mmsv_trans_file'})]
        
        print(f"📁 파일 테이블 행 {len(file_rows)}개 발견")
        return file_rows
        
    except Exception as e:
        print(f"❌ 파일 테이블 행 탐색 실패: {e}")
        return []

def extract_file_info_from_row(row):
    """
    테이블 행에서 파일 정보 추출
    
    Args:
        row: BeautifulSoup tr 요소
        
    Returns:
        dict: 파일 정보 딕셔너리
    """
    file_info = {
        'filename': '',
        'is_complete': False,
        'size': '',
        'quality': ''
    }
    
    try:
        tds = row.find_all('td')
        if len(tds) >= 5:
            # 1. 파일명 추출 (두 번째 td)
            filename_td = tds[1]
            filename_elements = filename_td.find_all(text=True)
            filename = ''.join(filename_elements).strip()
            
            # 파일 아이콘 및 불필요한 공백 제거
            filename = re.sub(r'\s+', ' ', filename).strip()
            file_info['filename'] = filename
            
            # 2. 화질 추출
            if '360P' in filename:
                file_info['quality'] = '360P'
            elif '450P' in filename:
                file_info['quality'] = '450P'
            elif '720P' in filename:
                file_info['quality'] = '720P'
            
            # 3. 사이즈 정보 (네 번째 td)
            if len(tds) >= 4:
                size_td = tds[3]
                size_text = size_td.get_text().strip()
                file_info['size'] = size_text
            
            # 4. 업로드 완료 여부 (다섯 번째 td의 PLAY 버튼)
            if len(tds) >= 5:
                play_td = tds[4]
                # title="새창으로 바로재생" 속성을 가진 버튼 찾기
                play_button = play_td.find('button', {'title': '새창으로 바로재생'})
                file_info['is_complete'] = play_button is not None
                
                # class="vodEnable"도 추가 확인
                if not file_info['is_complete']:
                    vod_button = play_td.find('button', {'class': 'vodEnable'})
                    if vod_button and vod_button.get('title') == '새창으로 바로재생':
                        file_info['is_complete'] = True
        
        return file_info
        
    except Exception as e:
        print(f"❌ 파일 정보 추출 실패: {e}")
        return file_info

def perform_file_verification(driver, title):
    """
    현재 페이지에서 파일 검증 수행
    
    Args:
        driver: 웹드라이버 객체
        title (str): 게시물 제목
        
    Returns:
        dict: 검증 결과
    """
    try:
        # 1. HTML 파싱
        html_content = driver.page_source
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 2. 작품명 추출
        show_name = extract_show_name_from_title(title)
        print(f"📝 작품명 추출: '{show_name}'")
        
        # 3. 파일 목록 테이블 행들 찾기
        file_rows = find_file_table_rows(soup)
        
        # 4. 각 파일 정보 추출
        found_files = {}
        for row in file_rows:
            file_info = extract_file_info_from_row(row)
            if file_info['filename'] and file_info['quality']:
                found_files[file_info['quality']] = file_info
                print(f"📄 파일 발견: {file_info['quality']} - {file_info['filename'][:50]}...")
        
        # 5. 필요 화질 확인 (450P, 720P)
        required_qualities = ['450P', '720P']
        verification_result = {
            'show_name': show_name,
            'found_files': found_files,
            'required_qualities': required_qualities,
            'is_complete': True,
            'missing_qualities': [],
            'incomplete_files': []
        }
        
        # 6. 각 필수 화질별 확인
        for quality in required_qualities:
            if quality not in found_files:
                verification_result['is_complete'] = False
                verification_result['missing_qualities'].append(quality)
                print(f"❌ {quality} 파일 없음")
            else:
                file_info = found_files[quality]
                if not file_info['is_complete']:
                    verification_result['is_complete'] = False
                    verification_result['incomplete_files'].append(quality)
                    print(f"⏳ {quality} 파일 업로드 미완료")
                else:
                    print(f"✅ {quality} 파일 업로드 완료")
        
        return verification_result
        
    except Exception as e:
        print(f"❌ 파일 검증 중 오류: {e}")
        return None

def safe_return_to_original_page(driver, original_url, max_retries=3):
    """
    안전한 원본 페이지 복귀
    
    Args:
        driver: 웹드라이버 객체
        original_url (str): 복귀할 원본 URL
        max_retries (int): 최대 재시도 횟수
        
    Returns:
        bool: 복귀 성공 여부
    """
    for attempt in range(max_retries):
        try:
            print(f"🔙 페이지 복귀 시도 {attempt + 1}/{max_retries}")
            driver.get(original_url)
            
            # 페이지 로딩 확인
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(2)  # 안정화 시간
            
            # 게시판 목록인지 확인
            board_list_elements = driver.find_elements(By.CLASS_NAME, "b_num")
            if board_list_elements:
                print(f"✅ 게시판 목록 페이지 복귀 성공")
                return True
            
        except Exception as e:
            print(f"⚠️ 복귀 시도 {attempt + 1} 실패: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
    
    print(f"❌ 모든 복귀 시도 실패")
    return False

def check_ent_post_completion(driver, post_url, title):
    """
    ENT 게시물 완료 여부 검증 메인 함수
    
    Args:
        driver: 웹드라이버 객체
        post_url (str): 게시물 상세 페이지 URL
        title (str): 게시물 제목
        
    Returns:
        dict or None: 검증 결과 딕셔너리 또는 None (실패시)
    """
    # 현재 게시판 목록 페이지 URL 저장
    original_url = driver.current_url
    print(f"📍 현재 페이지 저장: {original_url}")
    
    try:
        # ENT 게시물 상세 페이지로 이동
        print(f"🎬 ENT 상세 페이지 방문")
        driver.get(post_url)
        
        # 페이지 로딩 대기
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(3)  # 추가 로딩 시간
        
        # 파일 검증 로직 수행
        verification_result = perform_file_verification(driver, title)
        
        return verification_result
        
    except TimeoutException:
        print(f"❌ ENT 페이지 로딩 타임아웃")
        return None
    except Exception as e:
        print(f"❌ ENT 검증 중 오류: {e}")
        return None
        
    finally:
        # 반드시 원본 페이지로 복귀 (성공/실패 관계없이)
        success = safe_return_to_original_page(driver, original_url)
        if not success:
            # 복귀 실패시 브라우저 새로고침 시도
            try:
                driver.refresh()
                time.sleep(3)
            except:
                pass

def verify_board_list_page(driver):
    """
    현재 페이지가 게시판 목록인지 확인
    
    Args:
        driver: 웹드라이버 객체
        
    Returns:
        bool: 게시판 목록 페이지 여부
    """
    try:
        # 게시판 목록 특징적 요소들 확인
        indicators = [
            ("게시물 번호", By.CLASS_NAME, "b_num"),
            ("파일 아이콘", By.XPATH, "//img[contains(@src, 'file_icon.gif')]"),
            ("제목 링크", By.XPATH, "//a[contains(@href, 'javascript:upTopUrl')]")
        ]
        
        for name, by, selector in indicators:
            elements = driver.find_elements(by, selector)
            if elements:
                print(f"✅ 게시판 목록 확인: {name} 요소 발견")
                return True
        
        print(f"❌ 게시판 목록이 아닌 페이지")
        return False
        
    except Exception as e:
        print(f"❌ 페이지 상태 검증 실패: {e}")
        return False