import random
import time
import json
import configparser
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

def load_config(config_file="HF_env.ini"):
    """환경 설정 파일 로드"""
    try:
        config = configparser.ConfigParser()
        config.read(config_file, encoding='utf-8')
        return config
    except Exception as e:
        print(f"❌ 설정 파일 로드 실패: {e}")
        return None

def get_site_list(config):
    """사이트 목록 가져오기"""
    try:
        if config and config.has_option('previsit', 'site_list_json'):
            site_list_str = config.get('previsit', 'site_list_json')
            return json.loads(site_list_str)
    except Exception as e:
        print(f"⚠️ 사이트 목록 로드 실패, 기본값 사용: {e}")
    
    # 기본 사이트 목록
    return [
        "https://www.naver.com",
        "https://www.google.com", 
        "https://www.youtube.com",
        "https://www.daum.net",
        "https://www.coupang.com"
    ]

def get_random_visit_count(config):
    """무작위 방문 수 가져오기"""
    try:
        if config and config.has_option('previsit', 'random_visit'):
            return config.getint('previsit', 'random_visit')
    except:
        pass
    return 3

def get_network_delay(config):
    """네트워크 지연 시간 가져오기"""
    try:
        if config and config.has_option('env', 'network_delay'):
            return config.getint('env', 'network_delay')
    except:
        pass
    return 3

def create_optimized_driver():
    """최적화된 크롬 드라이버 생성"""
    options = uc.ChromeOptions()
    
    # 안전한 기본 옵션들만 사용
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    
    # 비밀번호 저장 방지 설정 (가장 중요)
    prefs = {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.default_content_setting_values.notifications": 2
    }
    options.add_experimental_option("prefs", prefs)
    
    try:
        # 기본 설정으로 드라이버 생성
        print("🔧 Chrome 드라이버 생성 중...")
        driver = uc.Chrome(options=options)
        
        # 브라우저 창 설정
        try:
            driver.set_window_position(20, 0)
            driver.set_window_size(670, 500)
            print("✅ 브라우저 창 설정 완료")
        except Exception as e:
            print(f"⚠️ 브라우저 크기 설정 실패: {e}")
        
        print("✅ Chrome 드라이버 생성 완료")
        return driver
        
    except Exception as e:
        print(f"❌ 기본 드라이버 생성 실패: {e}")
        
        # 폴백: 최소 옵션으로 재시도
        try:
            print("🔄 최소 옵션으로 드라이버 재생성 시도...")
            minimal_options = uc.ChromeOptions()
            minimal_options.add_argument('--no-sandbox')
            minimal_options.add_argument('--disable-dev-shm-usage')
            
            # 최소한의 비밀번호 저장 방지만
            minimal_prefs = {
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False
            }
            minimal_options.add_experimental_option("prefs", minimal_prefs)
            
            driver = uc.Chrome(options=minimal_options)
            
            try:
                driver.set_window_position(400, 0)
                driver.set_window_size(1000, 800)
            except:
                pass
            
            print("✅ 폴백 드라이버 생성 완료")
            return driver
            
        except Exception as e2:
            print(f"❌ 폴백 드라이버 생성도 실패: {e2}")
            
            # 최후 수단: 옵션 없이 기본 드라이버
            try:
                print("🔄 기본 옵션 없이 드라이버 재시도...")
                driver = uc.Chrome()
                
                try:
                    driver.set_window_position(400, 0)
                    driver.set_window_size(1000, 800)
                except:
                    pass
                
                print("✅ 기본 드라이버 생성 완료")
                return driver
                
            except Exception as e3:
                print(f"❌ 모든 드라이버 생성 방법 실패: {e3}")
                raise

def random_scroll_behavior(driver):
    """랜덤 스크롤 동작으로 봇 감지 우회"""
    try:
        if random.choice([True, False]):
            # 아래로 스크롤
            scroll_distance = random.randint(100, 500)
            driver.execute_script(f"window.scrollBy(0, {scroll_distance});")
            time.sleep(random.uniform(0.5, 1.5))
            
            # 다시 위로 스크롤
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(random.uniform(0.3, 1.0))
    except Exception as e:
        print(f"⚠️ 스크롤 동작 실패: {e}")

def visit_site_safely(driver, site_url, visit_index, total_visits, network_delay):
    """안전하게 사이트 방문"""
    try:
        print(f"🔗 [{visit_index}/{total_visits}] 방문 중: {site_url}")
        
        # 페이지 로드 (타임아웃 설정)
        driver.set_page_load_timeout(15)
        driver.get(site_url)
        
        # 페이지 로딩 대기
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
        except TimeoutException:
            print(f"⚠️ [{visit_index}/{total_visits}] 페이지 로딩 타임아웃, 계속 진행")
        
        # 랜덤 스크롤 동작
        random_scroll_behavior(driver)
        
        # 네트워크 지연 시간
        delay = network_delay + random.uniform(0.5, 2.0)
        time.sleep(delay)
        
        print(f"✅ [{visit_index}/{total_visits}] 방문 완료")
        return True
        
    except TimeoutException:
        print(f"⚠️ [{visit_index}/{total_visits}] 방문 타임아웃: {site_url}")
        return False
    except WebDriverException as e:
        print(f"⚠️ [{visit_index}/{total_visits}] 웹드라이버 오류: {e}")
        return False
    except Exception as e:
        print(f"⚠️ [{visit_index}/{total_visits}] 방문 실패: {e}")
        return False

def previsit(site_list=None, random_visit=None, config_file="HF_env.ini"):
    """
    최적화된 사전 방문 함수
    
    Args:
        site_list (list): 사이트 목록 (None이면 설정 파일에서 로드)
        random_visit (int): 방문 수 (None이면 설정 파일에서 로드)
        config_file (str): 설정 파일 경로
        
    Returns:
        driver: 크롬 드라이버 객체
    """
    
    # 설정 파일 로드
    config = load_config(config_file)
    
    # 설정값 가져오기
    if site_list is None:
        site_list = get_site_list(config)
    
    if random_visit is None:
        random_visit = get_random_visit_count(config)
    
    network_delay = get_network_delay(config)
    
    # 방문할 사이트 수 검증
    if random_visit > len(site_list):
        random_visit = len(site_list)
        print(f"⚠️ 방문 수가 사이트 수보다 많아 {random_visit}개로 조정")
    
    print(f"🚀 브라우저 실행 중... 무작위 {random_visit}개 사이트 방문 예정")
    
    # 드라이버 생성
    try:
        driver = create_optimized_driver()
    except Exception as e:
        print(f"❌ 드라이버 생성 실패: {e}")
        raise
    
    if not driver:
        raise Exception("드라이버 생성에 실패했습니다.")
    
    # 무작위 사이트 선택
    try:
        random_sites = random.sample(site_list, random_visit)
    except ValueError as e:
        print(f"⚠️ 사이트 선택 오류: {e}")
        random_sites = site_list[:random_visit]
    
    # 사이트 방문
    successful_visits = 0
    for idx, site in enumerate(random_sites, 1):
        if visit_site_safely(driver, site, idx, random_visit, network_delay):
            successful_visits += 1
        
        # 방문 간격 (마지막 사이트가 아닌 경우)
        if idx < len(random_sites):
            time.sleep(random.uniform(1, 3))
    
    print(f"🎉 사전 방문 완료! {successful_visits}/{random_visit}개 사이트 방문 성공")
    
    if successful_visits == 0:
        print("⚠️ 모든 사이트 방문 실패, 드라이버는 정상 동작")
    
    return driver