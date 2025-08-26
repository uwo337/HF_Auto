import psutil
import json
import os
import sys
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains

def send_to_pipe(current_url, target_url):
    pipe_name = r'\\.\pipe\HanAutobotPipe'
    payload = {
        "current_url": current_url,
        "target_url": target_url
    }
    message = json.dumps(payload)

    try:
        with open(pipe_name, 'w') as pipe:
            pipe.write(message + '\n')  # 수신 측은 readline()으로 처리
        print("[PIPE] HanAutobotPipe에 전송 성공")
        return True
    
    except Exception as e:
        print(f"[PIPE] 전송 실패: {e}")
        return False

def han_login(driver, login_info, network_delay=3):
    """로그인 처리"""
    try:
        print(f"🔑 로그인 페이지 접속: {login_info['login_url']}")
        driver.get(login_info['login_url'])
        time.sleep(network_delay)
        
        # 아이디 입력
        try:
            id_field = driver.find_element(By.ID, "mb_id")
            id_field.clear()
            id_field.send_keys(login_info['user_id'])
            print(f"✅ 아이디 입력: {login_info['user_id']}")
        except Exception as e:
            print(f"❌ 아이디 입력 실패: {e}")
            return False
        
        # 비밀번호 입력
        try:
            pw_field = driver.find_element(By.ID, "mb_pw")
            pw_field.clear()
            pw_field.send_keys(login_info['user_pw'])
            print("✅ 비밀번호 입력 완료")
        except Exception as e:
            print(f"❌ 비밀번호 입력 실패: {e}")
            return False
        
        # 로그인 버튼 클릭
        try:
            login_button = driver.find_element(By.XPATH, "//img[contains(@src, 'submit_button.gif')]/ancestor::a")
            login_button.click()
            print("✅ 로그인 버튼 클릭")
        except Exception as e:
            print(f"❌ 로그인 버튼 클릭 실패: {e}")
            # 다른 로그인 버튼 패턴 시도
            try:
                login_button = driver.find_element(By.XPATH, "//input[@type='submit' or @type='image']")
                login_button.click()
                print("✅ 대체 로그인 버튼 클릭")
            except:
                return False
        
        time.sleep(network_delay)
        
        # 로그인 성공 확인
        current_url = driver.current_url
        if "login" not in current_url.lower():
            print("✅ 로그인 성공")
            return True
        else:
            print("❌ 로그인 실패 - URL에 여전히 login 포함")
            return False
            
    except Exception as e:
        print(f"❌ 로그인 중 오류: {e}")
        return False

def is_already_running(process_name):
    """프로세스 중복 실행 확인"""
    try:
        current_pid = os.getpid()
        current_script = os.path.basename(sys.argv[0]) if sys.argv else process_name
        
        # Thonny, PyCharm, VSCode 등 IDE 실행 환경 감지
        ide_keywords = ['thonny', 'pycharm', 'code', 'vscode', 'idle', 'spyder', 'jupyter']
        current_cmdline = ' '.join(sys.argv).lower()
        is_ide_execution = any(ide in current_cmdline for ide in ide_keywords)
        
        # IDE에서 실행 중이면 중복 체크 건너뛰기
        if is_ide_execution:
            print("💡 IDE 환경에서 실행 중 - 중복 실행 체크 건너뛰기")
            return False
        
        # 실제 스크립트 이름으로만 정확히 체크
        target_script_name = process_name
        
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['pid'] == current_pid:
                    continue
                
                cmdline = proc.info.get('cmdline')
                if not cmdline:
                    continue
                
                cmdline_str = ' '.join(cmdline)
                
                # IDE 프로세스는 제외
                if any(ide in cmdline_str.lower() for ide in ide_keywords):
                    continue
                
                # python 실행이면서 대상 스크립트 파일이 포함된 경우만 체크
                if ('python' in cmdline_str.lower() and 
                    target_script_name in cmdline_str and
                    not any(ide in cmdline_str.lower() for ide in ide_keywords)):
                    
                    # 정확히 같은 스크립트 파일인지 확인
                    script_found = False
                    for arg in cmdline:
                        if target_script_name in arg and arg.endswith('.py'):
                            script_found = True
                            break
                    
                    if script_found:
                        print(f"⚠️ 프로그램이 이미 실행 중입니다. PID: {proc.info['pid']}")
                        print(f"   명령줄: {cmdline_str}")
                        return True
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        
        return False
        
    except Exception as e:
        print(f"❌ 프로세스 확인 중 오류: {e}")
        return False

def kill_existing_processes(process_name):
    """기존 프로세스 종료"""
    try:
        current_pid = os.getpid()
        current_script = os.path.basename(sys.argv[0]) if sys.argv else process_name
        killed_count = 0
        
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['pid'] == current_pid:
                    continue
                
                cmdline = proc.info.get('cmdline')
                if cmdline:
                    cmdline_str = ' '.join(cmdline)
                    if (process_name in cmdline_str or 
                        current_script in cmdline_str or
                        'python' in cmdline_str.lower() and process_name in cmdline_str):
                        proc.kill()
                        killed_count += 1
                        print(f"🔪 프로세스 종료됨: PID {proc.info['pid']}")
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        
        if killed_count > 0:
            print(f"✅ {killed_count}개의 기존 프로세스 종료 완료")
            time.sleep(2)  # 프로세스 정리 대기
        
        return killed_count > 0
        
    except Exception as e:
        print(f"❌ 프로세스 종료 중 오류: {e}")
        return False

def validate_pipe_connection(pipe_name=r'\\.\pipe\HanAutobotPipe'):
    """Named Pipe 연결 상태 확인"""
    try:
        # 테스트 메시지 전송
        test_payload = {'test': 'connection_check', 'timestamp': time.time()}
        return send_to_pipe(test_payload, pipe_name)
        
    except Exception as e:
        print(f"❌ Named Pipe 연결 확인 실패: {e}")
        return False

def safe_driver_quit(driver):
    """드라이버 안전 종료"""
    try:
        if driver:
            driver.quit()
            print("✅ 드라이버 종료 완료")
            return True
    except Exception as e:
        print(f"⚠️ 드라이버 종료 중 오류: {e}")
        return False

def get_system_info():
    """시스템 정보 반환"""
    try:
        info = {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent if os.name != 'nt' else psutil.disk_usage('C:\\').percent,
            'process_count': len(psutil.pids())
        }
        return info
    except Exception as e:
        print(f"❌ 시스템 정보 조회 실패: {e}")
        return None

def log_message(message, level="INFO"):
    """로그 메시지 출력"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")

def create_backup_config(config_file="HF_env.ini"):
    """설정 파일 백업"""
    try:
        if os.path.exists(config_file):
            backup_file = f"{config_file}.backup.{int(time.time())}"
            import shutil
            shutil.copy2(config_file, backup_file)
            print(f"💾 설정 파일 백업 완료: {backup_file}")
            return backup_file
    except Exception as e:
        print(f"❌ 설정 파일 백업 실패: {e}")
    return None

def validate_url(url):
    """URL 유효성 검사"""
    try:
        import urllib.parse
        result = urllib.parse.urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False

def clean_filename(filename):
    """파일명에서 특수문자 제거"""
    import re
    # Windows에서 사용할 수 없는 문자들 제거
    cleaned = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # 연속된 공백을 하나로 통일
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def ensure_directory_exists(directory_path):
    """디렉토리가 없으면 생성"""
    try:
        if not os.path.exists(directory_path):
            os.makedirs(directory_path)
            print(f"📁 디렉토리 생성: {directory_path}")
            return True
        return True
    except Exception as e:
        print(f"❌ 디렉토리 생성 실패: {e}")
        return False

def get_current_timestamp():
    """현재 시간 문자열 반환"""
    return time.strftime("%Y-%m-%d %H:%M:%S")

def safe_int_convert(value, default=0):
    """안전한 정수 변환"""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def safe_float_convert(value, default=0.0):
    """안전한 실수 변환"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default
    
    from datetime import datetime, timedelta
    