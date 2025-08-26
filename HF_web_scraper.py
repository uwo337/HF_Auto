import time
import json
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# 기존 모듈 import
from HF_previsit import previsit
from HF_extract_matching_posts import extract_matching_posts
from HF_util import send_to_pipe
from HF_config_manager import get_filtering_settings, load_config

def initialize_driver_and_login(config_file="HF_env.ini", skip_previsit=False):
    """드라이버 초기화 및 로그인"""
    try:
        if not skip_previsit:
            print("🚀 드라이버 초기화 및 사전 방문 시작...")
            # 사전 방문으로 드라이버 생성
            driver = previsit(config_file=config_file)
        else:
            print("🚀 드라이버 초기화 (사전 방문 생략)...")
            # 사전 방문 없이 드라이버만 생성
            from HF_previsit import create_optimized_driver
            driver = create_optimized_driver()
        
        if not driver:
            print("❌ 드라이버 생성 실패")
            return None
        
        print("🔑 로그인 처리 중...")
        login_success = perform_login(driver, config_file)
        
        if login_success:
            print("✅ 드라이버 초기화 및 로그인 완료")
            return driver
        else:
            print("❌ 로그인 실패")
            try:
                driver.quit()
            except:
                pass
            return None
            
    except Exception as e:
        print(f"❌ 드라이버 초기화 실패: {e}")
        return None

def perform_login(driver, config_file="HF_env.ini"):
    """로그인 수행"""
    try:
        from HF_config_manager import get_login_info, load_config
        
        config = load_config(config_file)
        if not config:
            print("❌ 설정 파일 로드 실패")
            return False
            
        login_info = get_login_info(config)
        
        # 로그인 페이지로 이동
        print(f"🌐 로그인 페이지 접속: {login_info['login_url']}")
        driver.get(login_info['login_url'])
        
        # 페이지 로딩 대기
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(3)
        
        # 로그인 폼 입력
        try:
            id_field = driver.find_element(By.ID, "mb_id")
            pw_field = driver.find_element(By.ID, "mb_pw")
            
            id_field.clear()
            id_field.send_keys(login_info['user_id'])
            
            pw_field.clear()
            pw_field.send_keys(login_info['user_pw'])
            
            print("✅ 로그인 정보 입력 완료")
            
        except NoSuchElementException as e:
            print(f"❌ 로그인 폼 요소를 찾을 수 없음: {e}")
            return False
        
        # 로그인 버튼 클릭
        try:
            login_button = driver.find_element(By.XPATH, "//img[contains(@src, 'submit_button.gif')]/ancestor::a")
            login_button.click()
            print("✅ 로그인 버튼 클릭")
        except NoSuchElementException:
            try:
                # 대체 로그인 버튼 패턴
                login_button = driver.find_element(By.XPATH, "//input[@type='submit']")
                login_button.click()
                print("✅ 대체 로그인 버튼 클릭")
            except NoSuchElementException:
                print("❌ 로그인 버튼을 찾을 수 없음")
                return False
        
        time.sleep(3)
        
        # 로그인 성공 확인 (URL 변화 또는 특정 요소 존재로 확인)
        current_url = driver.current_url
        if "login" not in current_url.lower():
            print("✅ 로그인 성공 확인 (URL 변화)")
            return True
        else:
            # 추가 확인: 로그인 상태를 나타내는 요소 검색
            try:
                # 로그아웃 링크가 있으면 로그인 성공
                logout_elements = driver.find_elements(By.XPATH, "//a[contains(@href, 'logout') or contains(text(), '로그아웃')]")
                if logout_elements:
                    print("✅ 로그인 성공 확인 (로그아웃 링크 존재)")
                    return True
                else:
                    print("❌ 로그인 실패 - 로그인 상태 확인 불가")
                    return False
            except:
                print("❌ 로그인 상태 확인 중 오류")
                return False
            
    except Exception as e:
        print(f"❌ 로그인 중 오류 발생: {e}")
        return False

def clean_board_title(title):
    """게시판 제목에서 특수문자 제거 (한글, 영문, 숫자만 유지)"""
    import re
    
    try:
        # 한글, 영문자, 숫자, 공백만 유지하고 나머지 제거
        cleaned = re.sub(r'[^가-힣a-zA-Z0-9\s]', '', title)
        
        # 연속된 공백을 하나로 통일하고 앞뒤 공백 제거
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned if cleaned else "게시판"
        
    except Exception as e:
        print(f"❌ 게시판 제목 정리 실패: {e}")
        return title

def extract_board_name(driver, bbs_url):
    """게시판 제목 추출"""
    try:
        # 현재 페이지의 HTML 소스 가져오기
        html_content = driver.page_source
        
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 게시판 제목 찾기 - 여러 패턴 시도
        patterns = [
            # 패턴 1: strong 태그 안의 텍스트
            ('strong', None, lambda tag: '┣' in tag.get_text() or 'HD' in tag.get_text() or '드라마' in tag.get_text()),
            # 패턴 2: font 태그의 strong 자식
            ('font', {'color': '#F26284'}, lambda tag: tag.find('strong')),
            # 패턴 3: href가 bbs.php를 포함하는 링크의 strong
            ('a', None, lambda tag: 'bbs.php' in tag.get('href', '') and tag.find('strong')),
            # 패턴 4: 게시판 제목이 포함된 일반적인 패턴
            ('td', None, lambda tag: tag.get_text() and any(keyword in tag.get_text() for keyword in ['게시판', '드라마', '예능', '뉴스']))
        ]
        
        for tag_name, attrs, condition in patterns:
            try:
                elements = soup.find_all(tag_name, attrs) if attrs else soup.find_all(tag_name)
                
                for element in elements:
                    if condition(element):
                        if tag_name == 'strong':
                            board_title = element.get_text().strip()
                        else:
                            strong_tag = element.find('strong') if tag_name != 'td' else element
                            if strong_tag:
                                board_title = strong_tag.get_text().strip()
                            else:
                                continue
                        
                        # 특수문자 제거
                        cleaned_title = clean_board_title(board_title)
                        
                        if cleaned_title and cleaned_title != "게시판" and len(cleaned_title) > 1:
                            print(f"🏷️ 게시판 제목 추출: '{board_title}' → '{cleaned_title}'")
                            return cleaned_title
            except Exception as e:
                continue
        
        # 실패 시 URL에서 bbscode 또는 clubid 추출
        import urllib.parse
        parsed_url = urllib.parse.urlparse(bbs_url)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        
        # bbscode 매핑 사용
        if 'bbscode' in query_params:
            bbscode = query_params['bbscode'][0]
            from HF_config_manager import extract_board_name_from_url
            board_name = extract_board_name_from_url(bbs_url)
            print(f"🏷️ URL에서 게시판명 추출: '{board_name}'")
            return board_name
        
        # clubid로 구분
        if 'clubid' in query_params:
            club_id = query_params['clubid'][0]
            cleaned_club_id = clean_board_title(club_id.capitalize())
            print(f"🏷️ URL에서 게시판명 추출: '{club_id}' → '{cleaned_club_id}'")
            return cleaned_club_id
        
        return "게시판"
        
    except Exception as e:
        print(f"❌ 게시판 제목 추출 실패: {e}")
        return "게시판"

def monitor_boards(driver, target_name, target_bbs_list, request_entry, system_settings, callback=None):
    """게시판 모니터링 - 수정: existing_entries 전달로 중복 검색 방지"""
    new_posts = []
    
    if not target_bbs_list:
        print("❌ 모니터링할 게시판이 없습니다.")
        return new_posts
    
    # 필터링 설정 로드
    config = load_config()
    filtering_settings = get_filtering_settings(config)
    
    print(f"📋 필터링 설정:")
    print(f"   - 화질별 모음 건너뛰기: {filtering_settings['skip_quality_collection']}")
    print(f"   - ENT 검증 활성화: {filtering_settings['ent_verification']}")
    print(f"   - ENT 필요 화질: {filtering_settings['ent_required_qualities']}")
    print(f"   - ENT 검증 타임아웃: {filtering_settings['ent_verification_timeout']}초")
    print(f"   - 글로벌 중복 체크: 제목만 비교 (ENT 검증 전에 수행)")
    
    for bbs_info in target_bbs_list:
        try:
            bbs_name = bbs_info.get('name', '알 수 없음')
            bbs_url = bbs_info.get('url', '')
            start_number = bbs_info.get('start_number', 0)
            
            if not bbs_url:
                print(f"❌ [{bbs_name}] URL이 없습니다.")
                continue
            
            print(f"🔍 [{bbs_name}] 게시판 검색 중... (시작번호: {start_number})")
            
            # 🔥 수정: 기존 항목을 전달하여 글로벌 중복 체크 활성화
            posts = extract_matching_posts(driver, bbs_url, target_name, start_number, request_entry)
            
            # 실제 게시판 제목 추출 (HTML에서)
            actual_board_name = extract_board_name(driver, bbs_url)
            
            if posts:
                print(f"✅ [{actual_board_name}] {len(posts)}개 게시물 발견")
                
                for title, url in posts:
                    # 🔥 수정된 중복 체크 로직: 제목만 비교 (URL 제거)
                    is_duplicate = False
                    title_normalized = title.strip().lower()
                    
                    for existing_entry in request_entry:
                        existing_title = existing_entry.get('title', '').strip().lower()
                        
                        # 제목만 일치하면 중복으로 판단 (URL 조건 제거)
                        if existing_title == title_normalized:
                            is_duplicate = True
                            print(f"🔄 중복 게시물 건너뛰기 (제목 일치): {title}")
                            break
                    
                    # 중복이 아닌 경우에만 처리
                    if not is_duplicate:
                        new_post = {
                            'title': title,
                            'url': url,
                            'request_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'bbs_name': actual_board_name
                        }
                        
                        new_posts.append(new_post)
                        request_entry.append(new_post)
                        
                        print(f"🆕 새 게시물 발견: {title}")
                        
                        # Named Pipe로 전송
                        target_url = "http://www.boadisk.com/club/basic/bbs.php?clubid=hiddenfile&bbscode=173426470368222"
                        current_url = new_post['url']
                        
                        send_to_pipe(current_url, target_url)
                        
                        # GUI 콜백 호출
                        if callback:
                            try:
                                callback(new_post)
                            except Exception as e:
                                print(f"❌ 콜백 함수 실행 오류: {e}")
                        
                        # 요청 간격 대기
                        time.sleep(system_settings.get('request_delay', 3))
            else:
                print(f"❌ [{actual_board_name}] 매칭 게시물 없음")
                
        except Exception as e:
            print(f"❌ [{bbs_name}] 모니터링 중 오류: {e}")
            continue
    
    return new_posts

def cleanup_old_entries(request_entry, max_entries=200):
    """오래된 항목 정리"""
    if len(request_entry) > max_entries:
        # 오래된 항목부터 제거
        removed_count = len(request_entry) - max_entries
        request_entry[:] = request_entry[-max_entries:]
        print(f"🧹 오래된 항목 {removed_count}개 정리 완료 (최대 {max_entries}개 유지)")

def get_monitoring_status(target_name, target_bbs_list, request_entry):
    """모니터링 상태 정보 반환"""
    return {
        'target_name': target_name or 'N/A',
        'total_boards': len(target_bbs_list) if target_bbs_list else 0,
        'total_entries': len(request_entry) if request_entry else 0,
        'last_check': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

def validate_driver(driver):
    """드라이버 상태 확인"""
    try:
        if not driver:
            return False
        # 간단한 JavaScript 실행으로 드라이버 상태 확인
        result = driver.execute_script("return document.readyState;")
        return result == "complete"
    except Exception as e:
        print(f"❌ 드라이버 상태 확인 실패: {e}")
        return False

def check_login_status(driver):
    """로그인 상태 확인"""
    try:
        if not driver:
            return False
            
        current_url = driver.current_url
        
        # URL에 login이 포함되어 있으면 로그아웃 상태
        if "login" in current_url.lower():
            print("❌ 로그인 페이지에 있음 - 로그아웃 상태")
            return False
        
        # 특정 요소 확인으로 로그인 상태 검증
        try:
            # 로그아웃 링크나 사용자 정보가 있는지 확인
            login_elements = driver.find_elements(By.XPATH, "//a[contains(@href, 'logout') or contains(text(), '로그아웃')]")
            if login_elements:
                print("✅ 로그인 상태 확인됨 (로그아웃 링크 존재)")
                return True
                
            # 마이페이지나 사용자 관련 요소 확인
            user_elements = driver.find_elements(By.XPATH, "//a[contains(@href, 'mypage') or contains(text(), '마이페이지')]")
            if user_elements:
                print("✅ 로그인 상태 확인됨 (마이페이지 링크 존재)")
                return True
                
        except Exception as e:
            print(f"⚠️ 로그인 상태 요소 확인 중 오류: {e}")
        
        # 기본적으로 로그인 페이지가 아니고 에러가 없으면 로그인된 것으로 간주
        print("✅ 로그인 상태로 추정됨")
        return True
        
    except Exception as e:
        print(f"❌ 로그인 상태 확인 실패: {e}")
        return False

def restart_driver_if_needed(driver, config_file="HF_env.ini"):
    """필요시 드라이버 상태 확인 및 재로그인만 수행"""
    
    # 1. 드라이버 기본 상태 확인
    if not validate_driver(driver):
        print("❌ 드라이버가 비정상 상태입니다. 재시작이 필요합니다.")
        try:
            driver.quit()
        except:
            pass
        # 재시작 시에는 사전 방문 생략
        return initialize_driver_and_login(config_file, skip_previsit=True)
    
    # 2. 로그인 상태 확인
    if not check_login_status(driver):
        print("🔑 로그인이 필요합니다. 재로그인 수행...")
        
        # 로그인만 다시 수행 (드라이버 재시작 없음)
        login_success = perform_login(driver, config_file)
        
        if not login_success:
            print("❌ 재로그인 실패. 드라이버 재시작...")
            try:
                driver.quit()
            except:
                pass
            # 재시작 시에는 사전 방문 생략
            return initialize_driver_and_login(config_file, skip_previsit=True)
        else:
            print("✅ 재로그인 성공")
    else:
        print("✅ 로그인 상태 유지됨")
    
    return driver

def safe_get_page(driver, url, max_retries=3):
    """안전한 페이지 로딩"""
    for attempt in range(max_retries):
        try:
            driver.get(url)
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            return True
        except TimeoutException:
            print(f"⚠️ 페이지 로딩 타임아웃 (시도 {attempt + 1}/{max_retries}): {url}")
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
        except Exception as e:
            print(f"❌ 페이지 로딩 오류 (시도 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
    
    return False