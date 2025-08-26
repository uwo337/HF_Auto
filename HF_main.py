"""
HF_main.py - HanAutobot 메인 프로그램
기존 모듈들을 활용한 게시물 자동 수집 시스템
"""

import threading
import time
import sys
import os
from datetime import datetime

# 기존 모듈들 import
from HF_config_manager import get_all_settings, create_default_config
from HF_gui_manager import (
    create_main_window, setup_gui_components, update_entry_list, 
    update_status_info, set_button_states, show_error_message, 
    show_info_message, show_warning_message, get_target_name_from_gui,
    clear_target_name, bind_button_events
)
from HF_target_bbs_dialog import show_target_bbs_dialog
from HF_web_scraper import (
    initialize_driver_and_login, restart_driver_if_needed, 
    monitor_boards, cleanup_old_entries
)
from HF_util import is_already_running, safe_driver_quit

# 전역 변수
driver = None
is_running = False
request_entry = []
target_bbs_settings = {}
monitoring_thread = None
root = None

def ensure_config_exists():
    """설정 파일 존재 확인"""
    config_file = "HF_env.ini"
    
    if not os.path.exists(config_file):
        print(f"⚠️ 설정 파일이 없습니다: {config_file}")
        print("🔧 기본 설정 파일을 생성합니다...")
        
        if create_default_config(config_file):
            print("✅ 기본 설정 파일 생성 완료")
            return True
        else:
            print("❌ 기본 설정 파일 생성 실패")
            return False
    
    print(f"✅ 설정 파일 확인 완료: {config_file}")
    return True

def convert_target_bbs_to_list():
    """타겟 게시판 설정을 리스트 형태로 변환"""
    bbs_list = []
    
    for bbscode, info in target_bbs_settings.items():
        bbs_list.append({
            'name': info['name'],
            'url': info['url'],
            'start_number': info.get('start_number', 0)  # 시작번호 추가
        })
        
        # 디버그 출력
        print(f"📋 게시판 설정: {info['name']} - 시작번호: {info.get('start_number', 0)}")
    
    return bbs_list

def filter_new_posts(new_posts, existing_posts):
    """새로운 게시물만 필터링"""
    filtered_posts = []
    
    for post in new_posts:
        # 제목과 URL이 모두 같은 게시물이 없으면 새 게시물
        is_duplicate = False
        for existing in existing_posts:
            if (existing.get('title') == post.get('title') and 
                existing.get('url') == post.get('url')):
                is_duplicate = True
                break
        
        if not is_duplicate:
            filtered_posts.append(post)
    
    return filtered_posts

def start_monitoring_handler():
    """모니터링 시작 핸들러"""
    global is_running, monitoring_thread, driver
    
    try:
        # Target Date 확인
        target_name = get_target_name_from_gui(root.input_frame)
        if not target_name:
            show_warning_message("입력 오류", "Target Date를 입력해주세요.")
            return
        
        # 타겟 게시판 확인
        if not target_bbs_settings:
            show_warning_message("설정 오류", "Target BBS 버튼을 눌러 게시판을 설정해주세요.")
            return
        
        # 드라이버 초기화 (필요시)
        if not driver:
            print("🔧 웹드라이버 초기화...")
            driver = initialize_driver_and_login()
            
            if not driver:
                show_error_message("드라이버 오류", "웹드라이버 초기화에 실패했습니다.")
                return
        
        # 모니터링 시작
        is_running = True
        set_button_states(root.control_frame, running=True)
        
        # 모니터링 스레드 시작
        monitoring_thread = threading.Thread(
            target=monitoring_loop, 
            args=(target_name,), 
            daemon=True
        )
        monitoring_thread.start()
        
        print(f"🎯 모니터링 시작: {target_name}")
        print(f"📋 타겟 게시판: {len(target_bbs_settings)}개")
        
    except Exception as e:
        print(f"❌ 모니터링 시작 오류: {e}")
        show_error_message("시작 오류", f"모니터링 시작 중 오류가 발생했습니다:\n{str(e)}")
        is_running = False
        set_button_states(root.control_frame, running=False)

def stop_monitoring_handler():
    """모니터링 중지 핸들러"""
    global is_running
    
    try:
        is_running = False
        set_button_states(root.control_frame, running=False)
        
        print("⏹️ 모니터링 중지")
        
        # 스레드 종료 대기
        if monitoring_thread and monitoring_thread.is_alive():
            monitoring_thread.join(timeout=5)
        
        show_info_message("모니터링 중지", "모니터링이 중지되었습니다.")
        
    except Exception as e:
        print(f"❌ 모니터링 중지 오류: {e}")

def reset_system_handler():
    """시스템 리셋 핸들러"""
    global request_entry, target_bbs_settings
    
    try:
        # 모니터링 중지
        stop_monitoring_handler()
        
        # 데이터 초기화
        request_entry.clear()
        target_bbs_settings.clear()
        
        # GUI 초기화
        clear_target_name(root.input_frame)
        update_entry_list(root.list_frame, request_entry)
        update_status_info(root.status_frame, target_bbs_settings)
        
        print("🔄 시스템 리셋 완료")
        
    except Exception as e:
        print(f"❌ 시스템 리셋 오류: {e}")
        show_error_message("리셋 오류", f"시스템 리셋 중 오류가 발생했습니다:\n{str(e)}")

def target_bbs_dialog_handler():
    """타겟 게시판 설정 다이얼로그 핸들러"""
    global target_bbs_settings
    
    try:
        result = show_target_bbs_dialog(root, target_bbs_settings)
        
        if result is not None:
            target_bbs_settings = result
            
            print(f"🎯 타겟 게시판 설정 업데이트: {len(result)}개 게시판")
            for bbscode, info in result.items():
                print(f"   - {info['name']}: 시작번호 {info['start_number']}")
            
            # 상태 정보 업데이트
            update_status_info(root.status_frame, target_bbs_settings)
            
    except Exception as e:
        print(f"❌ 타겟 게시판 설정 오류: {e}")
        show_error_message("설정 오류", f"타겟 게시판 설정 중 오류가 발생했습니다:\n{str(e)}")

def monitoring_loop(target_name):
    """모니터링 메인 루프"""
    global is_running, driver, request_entry
    
    consecutive_errors = 0
    max_consecutive_errors = 3
    
    # 설정 로드
    settings = get_all_settings()
    if not settings:
        print("❌ 설정 로드 실패")
        return
    
    system_settings = settings['system']
    check_interval = system_settings.get('check_interval', 300)  # 5분
    
    while is_running:
        try:
            print(f"🔍 모니터링 실행 - {datetime.now().strftime('%H:%M:%S')}")
            
            # 드라이버 상태 확인 및 재시작
            driver = restart_driver_if_needed(driver)
            if not driver:
                print("❌ 드라이버 재시작 실패")
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    print(f"❌ 연속 {max_consecutive_errors}회 오류 발생, 모니터링 중단")
                    break
                time.sleep(30)
                continue
            
            # 타겟 게시판 목록 변환
            target_bbs_list = convert_target_bbs_to_list()
            if not target_bbs_list:
                print("❌ 모니터링할 게시판이 없습니다.")
                break
            
            # 게시판 모니터링
            new_posts = monitor_boards(
                driver, 
                target_name, 
                target_bbs_list, 
                request_entry, 
                system_settings
            )
            
            # 새 게시물 처리
            if new_posts:
                print(f"🆕 새 게시물 {len(new_posts)}개 발견")
                
                # GUI 업데이트 (메인 스레드에서 실행)
                root.after(0, lambda: update_entry_list(root.list_frame, request_entry))
            
            # 성공하면 연속 오류 카운터 리셋
            consecutive_errors = 0
            
            # 오래된 항목 정리
            cleanup_old_entries(request_entry, max_entries=200)
            
            # 체크 간격 대기
            for i in range(check_interval):
                if not is_running:
                    break
                time.sleep(1)
            
        except Exception as e:
            print(f"❌ 모니터링 루프 오류: {e}")
            consecutive_errors += 1
            
            if consecutive_errors >= max_consecutive_errors:
                print(f"❌ 연속 {max_consecutive_errors}회 오류 발생, 모니터링 중단")
                root.after(0, lambda: show_error_message("모니터링 오류", 
                    f"연속 {max_consecutive_errors}회 오류가 발생하여 모니터링을 중단합니다."))
                break
            
            time.sleep(30)
    
    # 루프 종료시 상태 업데이트
    is_running = False
    root.after(0, lambda: set_button_states(root.control_frame, running=False))
    print("🔚 모니터링 루프 종료")

def setup_event_handlers():
    """이벤트 핸들러 설정"""
    callbacks = {
        'start_callback': start_monitoring_handler,
        'stop_callback': stop_monitoring_handler,
        'reset_callback': reset_system_handler,
        'target_bbs_callback': target_bbs_dialog_handler
    }
    
    frames = {
        'control_frame': root.control_frame,
        'input_frame': root.input_frame,
        'list_frame': root.list_frame,
        'status_frame': root.status_frame
    }
    
    bind_button_events(frames, callbacks)

def on_closing():
    """프로그램 종료 처리"""
    global is_running, driver
    
    print("🔚 프로그램 종료 중...")
    
    try:
        # 모니터링 중지
        is_running = False
        
        # 모니터링 스레드 종료 대기
        if monitoring_thread and monitoring_thread.is_alive():
            monitoring_thread.join(timeout=5)
        
        # 드라이버 종료
        if driver:
            safe_driver_quit(driver)
            driver = None
        
        print("✅ 프로그램 종료 완료")
        
    except Exception as e:
        print(f"❌ 프로그램 종료 중 오류: {e}")
    finally:
        try:
            root.destroy()
        except:
            pass
        sys.exit(0)

def main():
    """메인 함수"""
    global root
    
    print("=" * 60)
    print("🤖 HanAutobot 게시물 자동 수집 시스템")
    print("=" * 60)
    
    try:
        # 중복 실행 체크
        if is_already_running("HF_main.py"):
            print("❌ 프로그램이 이미 실행 중입니다.")
            input("Enter 키를 눌러 종료하세요...")
            return False
        
        # 설정 파일 확인
        if not ensure_config_exists():
            print("❌ 설정 파일 초기화 실패")
            input("Enter 키를 눌러 종료하세요...")
            return False
        
        # GUI 초기화
        print("🖥️ GUI 초기화 중...")
        root = create_main_window()
        gui_components = setup_gui_components(root)
        
        # GUI 컴포넌트들을 root에 추가
        root.input_frame = gui_components['input_frame']
        root.control_frame = gui_components['control_frame']
        root.list_frame = gui_components['list_frame']
        root.status_frame = gui_components['status_frame']
        
        # 이벤트 핸들러 설정
        setup_event_handlers()
        
        # 종료 처리
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        # 초기 상태 설정
        update_status_info(root.status_frame, target_bbs_settings)
        
        print("✅ HanAutobot 시스템 준비 완료")
        print("📋 사용법:")
        print("  1. Target Date 입력 (검색할 키워드)")
        print("  2. Target BBS 버튼으로 게시판 설정")
        print("  3. Start 버튼으로 모니터링 시작")
        print("  4. 발견된 게시물이 하단 리스트에 표시됨")
        
        # GUI 메인 루프 시작
        root.mainloop()
        
    except KeyboardInterrupt:
        print("\n🔚 사용자에 의한 프로그램 종료")
        on_closing()
    except Exception as e:
        print(f"❌ 프로그램 실행 중 오류: {e}")
        show_error_message("실행 오류", f"프로그램 실행 중 오류가 발생했습니다:\n{str(e)}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        print("❌ 프로그램 실행 실패")
        sys.exit(1)