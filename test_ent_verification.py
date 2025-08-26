"""
test_ent_verification.py - ENT 검증 기능 테스트 스크립트
새로 추가된 화질별 모음 필터링 및 ENT 검증 기능을 테스트하는 스크립트
"""

import time
import sys
import os

# 기존 모듈들 import
from HF_previsit import previsit
from HF_extract_matching_posts import extract_matching_posts, print_results, save_results
from HF_config_manager import get_all_settings, get_filtering_settings, load_config
from HF_ent_verifier import check_ent_post_completion, extract_show_name_from_title
from HF_util import safe_driver_quit

def test_show_name_extraction():
    """작품명 추출 기능 테스트"""
    print("=" * 60)
    print("🧪 작품명 추출 기능 테스트")
    print("=" * 60)
    
    test_titles = [
        "[tvN] 핸썸가이즈.E32.250717.HDTV.360P/450P/720P-ENT",
        "[SBS Plus] 나는 SOLO, 그 후 사랑은 계속된다.250717.HDTV.360P/450P/720P-ENT",
        "[MBC every1] 어서와 한국은 처음이지 시즌2.E376.250717.HDTV.360P/450P/720P-ENT",
        "[tvN STORY] 일타맘.E04.250717.HDTV.360P/450P/720P-ENT",
        "[Mnet] 엠 카운트다운 M Countdown.E897.250717.HDTV.360P/450P/720P-ENT"
    ]
    
    for title in test_titles:
        show_name = extract_show_name_from_title(title)
        print(f"📝 원본: {title}")
        print(f"✅ 추출: {show_name}")
        print("-" * 50)

def test_filtering_settings():
    """필터링 설정 로드 테스트"""
    print("=" * 60)
    print("🧪 필터링 설정 로드 테스트")
    print("=" * 60)
    
    config = load_config("HF_env.ini")
    if config:
        filtering_settings = get_filtering_settings(config)
        print("📋 필터링 설정:")
        for key, value in filtering_settings.items():
            print(f"   - {key}: {value}")
    else:
        print("❌ 설정 파일 로드 실패")

def test_single_post_extraction(target_name="250717"):
    """단일 게시판에서 게시물 추출 테스트"""
    print("=" * 60)
    print(f"🧪 게시물 추출 테스트 (키워드: {target_name})")
    print("=" * 60)
    
    # 드라이버 초기화
    print("🚀 드라이버 초기화 중...")
    try:
        driver = previsit(config_file="HF_env.ini")
        if not driver:
            print("❌ 드라이버 초기화 실패")
            return
        
        print("✅ 드라이버 초기화 완료")
        
        # 로그인 수행
        print("🔑 로그인 수행 중...")
        from HF_web_scraper import perform_login
        login_success = perform_login(driver, "HF_env.ini")
        
        if not login_success:
            print("❌ 로그인 실패")
            safe_driver_quit(driver)
            return
        
        print("✅ 로그인 성공")
        
        # 테스트할 게시판 URL (케이블 TV)
        test_bbs_url = "http://bbs.hanindisk.com/club/basic/bbs.php?clubid=bullseye&bbscode=144669927616705"
        
        print(f"🔍 게시판 테스트 시작: 케이블 TV")
        print(f"🎯 검색 키워드: {target_name}")
        
        # 게시물 추출
        posts = extract_matching_posts(driver, test_bbs_url, target_name, start_number=0)
        
        # 결과 출력
        print_results(posts)
        
        # 결과 저장
        if posts:
            save_results(posts, f"test_results_{target_name}.txt")
        
        # 드라이버 정리
        safe_driver_quit(driver)
        
    except Exception as e:
        print(f"❌ 테스트 중 오류: {e}")
        try:
            safe_driver_quit(driver)
        except:
            pass

def test_ent_verification_only():
    """ENT 검증 기능만 단독 테스트"""
    print("=" * 60)
    print("🧪 ENT 검증 기능 단독 테스트")
    print("=" * 60)
    
    # 드라이버 초기화
    try:
        driver = previsit(config_file="HF_env.ini")
        if not driver:
            print("❌ 드라이버 초기화 실패")
            return
        
        # 로그인
        from HF_web_scraper import perform_login
        login_success = perform_login(driver, "HF_env.ini")
        if not login_success:
            print("❌ 로그인 실패")
            safe_driver_quit(driver)
            return
        
        # 테스트할 ENT 게시물 (실제 URL 필요)
        test_ent_url = "http://bbs.hanindisk.com/club/basic/bbs.php?pgAction=view&clubid=bullseye&bbscode=144669927616705&idx=1450751"
        test_title = "[tvN] 핸썸가이즈.E32.250717.HDTV.360P/450P/720P-ENT"
        
        print(f"🎬 ENT 게시물 테스트")
        print(f"📝 제목: {test_title}")
        print(f"🔗 URL: {test_ent_url}")
        
        # ENT 검증 수행
        result = check_ent_post_completion(driver, test_ent_url, test_title)
        
        if result:
            print("\n📊 검증 결과:")
            print(f"   - 작품명: {result['show_name']}")
            print(f"   - 필요 화질: {result['required_qualities']}")
            print(f"   - 발견된 파일: {list(result['found_files'].keys())}")
            print(f"   - 완료 여부: {'✅ 완료' if result['is_complete'] else '❌ 미완료'}")
            
            if not result['is_complete']:
                if result['missing_qualities']:
                    print(f"   - 누락 화질: {result['missing_qualities']}")
                if result['incomplete_files']:
                    print(f"   - 미완료 파일: {result['incomplete_files']}")
        else:
            print("❌ ENT 검증 실패")
        
        # 드라이버 정리
        safe_driver_quit(driver)
        
    except Exception as e:
        print(f"❌ ENT 테스트 중 오류: {e}")
        try:
            safe_driver_quit(driver)
        except:
            pass

def test_quality_collection_filtering():
    """화질별 모음 필터링 테스트"""
    print("=" * 60)
    print("🧪 화질별 모음 필터링 테스트")
    print("=" * 60)
    
    test_titles = [
        "[SBS Plus] 나는 SOLO.250716.HDTV.H264.화질별 모음",  # 필터링 대상
        "[ENA] 살롱 드 홈즈.E10.250715.최종회.HDTV.H264.화질별 모음",  # 필터링 대상
        "[tvN] 핸썸가이즈.E32.250717.HDTV.360P/450P/720P-ENT",  # ENT 검증 대상
        "[SBS Life] 안목의 여왕 김남주.250717.HDTV.360P/450P/720P-ENT",  # ENT 검증 대상
        "[tvN] 유 퀴즈 온 더 블럭.E302.250716.HDTV.360P/450P/720P-ENT"  # ENT 검증 대상
    ]
    
    for title in test_titles:
        if "화질별 모음" in title:
            print(f"⏭️ 필터링 대상: {title}")
        elif "-ENT" in title:
            print(f"🎬 ENT 검증 대상: {title}")
        else:
            print(f"✅ 일반 처리 대상: {title}")

def show_test_menu():
    """테스트 메뉴 표시"""
    print("\n" + "=" * 60)
    print("🧪 ENT 검증 기능 테스트 메뉴")
    print("=" * 60)
    print("1. 작품명 추출 기능 테스트")
    print("2. 필터링 설정 로드 테스트") 
    print("3. 화질별 모음 필터링 테스트")
    print("4. ENT 검증 기능 단독 테스트")
    print("5. 전체 게시물 추출 테스트 (키워드: 250717)")
    print("6. 전체 게시물 추출 테스트 (키워드: 250718)")
    print("0. 종료")
    print("=" * 60)

def main():
    """메인 테스트 함수"""
    print("🤖 HanFullAutobot ENT 검증 기능 테스트")
    print("새로 추가된 화질별 모음 필터링 및 ENT 검증 기능을 테스트합니다.")
    
    while True:
        show_test_menu()
        
        try:
            choice = input("테스트를 선택하세요 (0-6): ").strip()
            
            if choice == "0":
                print("👋 테스트 종료")
                break
            elif choice == "1":
                test_show_name_extraction()
            elif choice == "2":
                test_filtering_settings()
            elif choice == "3":
                test_quality_collection_filtering()
            elif choice == "4":
                test_ent_verification_only()
            elif choice == "5":
                test_single_post_extraction("250717")
            elif choice == "6":
                test_single_post_extraction("250718")
            else:
                print("❌ 잘못된 선택입니다. 0-6 중에서 선택해주세요.")
            
            input("\nEnter 키를 눌러 계속...")
            
        except KeyboardInterrupt:
            print("\n👋 사용자에 의한 종료")
            break
        except Exception as e:
            print(f"❌ 오류 발생: {e}")
            input("\nEnter 키를 눌러 계속...")

if __name__ == "__main__":
    main()