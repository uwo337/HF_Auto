"""
HF_config_manager.py - 설정 파일 관리 모듈
기존 기능에 필터링 관련 설정 추가
"""

import configparser
import os
import json
from urllib.parse import urlparse, parse_qs

def load_config(config_file="HF_env.ini"):
    """설정 파일 로드"""
    try:
        config = configparser.ConfigParser()
        config.read(config_file, encoding='utf-8')
        return config
    except Exception as e:
        print(f"❌ 설정 파일 로드 실패: {e}")
        return None

def get_all_settings(config_file="HF_env.ini"):
    """모든 설정을 딕셔너리로 반환"""
    config = load_config(config_file)
    if not config:
        return None
    
    try:
        settings = {
            'folder': dict(config['folder']) if config.has_section('folder') else {},
            'login_env': dict(config['login_env']) if config.has_section('login_env') else {},
            'env': dict(config['env']) if config.has_section('env') else {},
            'bbs': dict(config['bbs']) if config.has_section('bbs') else {},
            'previsit': dict(config['previsit']) if config.has_section('previsit') else {},
            'filtering': dict(config['filtering']) if config.has_section('filtering') else {}  # 새로 추가
        }
        
        # 시스템 설정 추가 처리
        settings['system'] = {
            'check_interval': int(settings['env'].get('check_interval', 300)),
            'request_delay': int(settings['env'].get('network_delay', 3)),
            'concurrency': int(settings['env'].get('concurrency', 3))
        }
        
        # 필터링 설정 추가 처리
        settings['filtering'] = {
            'skip_quality_collection': settings['filtering'].get('skip_quality_collection', 'true').lower() == 'true',
            'ent_verification': settings['filtering'].get('ent_verification', 'true').lower() == 'true',
            'ent_required_qualities': [q.strip() for q in settings['filtering'].get('ent_required_qualities', '450P, 720P').split(',')],
            'ent_verification_timeout': int(settings['filtering'].get('ent_verification_timeout', 15))
        }
        
        return settings
        
    except Exception as e:
        print(f"❌ 설정 파싱 실패: {e}")
        return None

def get_login_info(config):
    """로그인 정보 추출"""
    if not config or not config.has_section('login_env'):
        return None
    
    try:
        return {
            'user_id': config.get('login_env', 'user_id'),
            'user_pw': config.get('login_env', 'user_pw'),
            'login_url': config.get('login_env', 'login_url')
        }
    except Exception as e:
        print(f"❌ 로그인 정보 추출 실패: {e}")
        return None

def get_filtering_settings(config):
    """필터링 설정 정보 추출 (새로운 기능)"""
    if not config:
        # 기본 설정 반환
        return {
            'skip_quality_collection': True,
            'ent_verification': True,
            'ent_required_qualities': ['450P', '720P'],
            'ent_verification_timeout': 15
        }
    
    try:
        if config.has_section('filtering'):
            return {
                'skip_quality_collection': config.getboolean('filtering', 'skip_quality_collection', fallback=True),
                'ent_verification': config.getboolean('filtering', 'ent_verification', fallback=True),
                'ent_required_qualities': [q.strip() for q in config.get('filtering', 'ent_required_qualities', fallback='450P, 720P').split(',')],
                'ent_verification_timeout': config.getint('filtering', 'ent_verification_timeout', fallback=15)
            }
        else:
            # 기본 설정 반환
            return {
                'skip_quality_collection': True,
                'ent_verification': True,
                'ent_required_qualities': ['450P', '720P'],
                'ent_verification_timeout': 15
            }
    except Exception as e:
        print(f"❌ 필터링 설정 추출 실패: {e}")
        return {
            'skip_quality_collection': True,
            'ent_verification': True,
            'ent_required_qualities': ['450P', '720P'],
            'ent_verification_timeout': 15
        }

def extract_board_name_from_url(bbs_url):
    """게시판 URL에서 게시판명 추출"""
    try:
        # bbscode 매핑 테이블
        bbscode_mapping = {
            "145104993547444": "HD 쇼오락",
            "145104994276825": "HD 드라마", 
            "145337918951283": "HD 케이블",
            "145355175319173": "HD 종합편성",
            "145105209664963": "HD 다큐시사",
            "145338153162491": "HD EBS",
            "144669643532633": "방영중 쇼오락",
            "144669651997322": "일일 드라마",
            "144669654288895": "월화 드라마",
            "144669897280300": "수목 드라마",
            "144669900244639": "특집 드라마",
            "144669902137414": "주말 드라마",
            "144669923585419": "다큐교양",
            "144669925321949": "뉴스시사",
            "144669927616705": "케이블 TV",
            "144669930151195": "종합편성채널",
            "145042266622593": "최신 스포츠"
        }
        
        # URL 파싱
        parsed_url = urlparse(bbs_url)
        query_params = parse_qs(parsed_url.query)
        
        # bbscode 추출
        if 'bbscode' in query_params:
            bbscode = query_params['bbscode'][0]
            return bbscode_mapping.get(bbscode, f"게시판({bbscode})")
        
        # clubid로 구분 (백업)
        if 'clubid' in query_params:
            club_id = query_params['clubid'][0]
            return club_id.capitalize()
        
        return "알 수 없는 게시판"
        
    except Exception as e:
        print(f"❌ 게시판명 추출 실패: {e}")
        return "게시판"

def create_default_config(config_file="HF_env.ini"):
    """기본 설정 파일 생성"""
    try:
        config = configparser.ConfigParser()
        
        # 기존 섹션들
        config['folder'] = {
            'webdefaultdown': 'C:\\Users\\Administrator\\Downloads',
            'downfolder': 'D:\\Down',
            'ffmpeg_path': 'D:\\ffmpeg\\bin\\ffmpeg.exe'
        }
        
        config['login_env'] = {
            'user_id': 'your_id',
            'user_pw': 'your_password',
            'login_url': 'http://bbs.hanindisk.com/login/index.php'
        }
        
        config['env'] = {
            'network_delay': '3',
            'concurrency': '3',
            'check_interval': '300',
            'video_ext': '.avi, .mp4, .mkv',
            'subtitle_ext': '.smi, .srt, .ass',
            'image_ext': '.jpg, .jpeg, .png, .webp',
            'skip_quality': '270P, 360P, 270p, 360p'
        }
        
        config['bbs'] = {
            'bbs1_url': 'http://www.boadisk.com/club/basic/bbs.php?clubid=hiddenfile&bbscode=173426470368222',
            'bbs2_url': 'http://www.boadisk.com/club/basic/bbs.php?clubid=world&bbscode=172933244218524',
            'bullseye_url': 'http://clubs.hanindisk.com/bullseye'
        }
        
        config['previsit'] = {
            'random_visit': '3',
            'site_list_json': json.dumps([
                "https://www.naver.com",
                "https://www.google.com", 
                "https://www.coupang.com",
                "https://www.youtube.com",
                "https://www.daum.net",
                "https://bobaedream.co.kr",
                "https://www.gmarket.co.kr",
                "https://damoang.net",
                "https://www.gasengi.com",
                "https://www.todayhumor.co.kr"
            ])
        }
        
        # 새로운 필터링 섹션 추가
        config['filtering'] = {
            'skip_quality_collection': 'true',
            'ent_verification': 'true', 
            'ent_required_qualities': '450P, 720P',
            'ent_verification_timeout': '15'
        }
        
        # 파일 저장
        with open(config_file, 'w', encoding='utf-8') as f:
            config.write(f)
        
        print(f"✅ 기본 설정 파일 생성됨: {config_file}")
        return True
        
    except Exception as e:
        print(f"❌ 기본 설정 파일 생성 실패: {e}")
        return False

def update_filtering_settings(config_file, settings):
    """필터링 설정 업데이트"""
    try:
        config = load_config(config_file)
        if not config:
            return False
        
        if not config.has_section('filtering'):
            config.add_section('filtering')
        
        # 설정 업데이트
        config.set('filtering', 'skip_quality_collection', str(settings.get('skip_quality_collection', True)))
        config.set('filtering', 'ent_verification', str(settings.get('ent_verification', True)))
        config.set('filtering', 'ent_required_qualities', ', '.join(settings.get('ent_required_qualities', ['450P', '720P'])))
        config.set('filtering', 'ent_verification_timeout', str(settings.get('ent_verification_timeout', 15)))
        
        # 파일 저장
        with open(config_file, 'w', encoding='utf-8') as f:
            config.write(f)
        
        print(f"✅ 필터링 설정 업데이트 완료")
        return True
        
    except Exception as e:
        print(f"❌ 필터링 설정 업데이트 실패: {e}")
        return False

def validate_config(config_file="HF_env.ini"):
    """설정 파일 유효성 검사"""
    try:
        config = load_config(config_file)
        if not config:
            return False, "설정 파일 로드 실패"
        
        # 필수 섹션 확인
        required_sections = ['login_env', 'env', 'previsit']
        for section in required_sections:
            if not config.has_section(section):
                return False, f"필수 섹션 누락: {section}"
        
        # 필수 키 확인
        required_keys = {
            'login_env': ['user_id', 'user_pw', 'login_url'],
            'env': ['network_delay', 'concurrency']
        }
        
        for section, keys in required_keys.items():
            for key in keys:
                if not config.has_option(section, key):
                    return False, f"필수 설정 누락: {section}.{key}"
        
        # 필터링 섹션 자동 생성 (선택사항)
        if not config.has_section('filtering'):
            print("⚠️ 필터링 섹션이 없어 기본값으로 생성합니다.")
            update_filtering_settings(config_file, {})
        
        return True, "설정 파일 유효"
        
    except Exception as e:
        return False, f"설정 파일 검증 오류: {e}"

def get_bbscode_list():
    """사용 가능한 게시판 bbscode 목록 반환"""
    return {
        "145104993547444": "HD 쇼오락",
        "145104994276825": "HD 드라마", 
        "145337918951283": "HD 케이블",
        "145355175319173": "HD 종합편성",
        "145105209664963": "HD 다큐시사",
        "145338153162491": "HD EBS",
        "144669643532633": "방영중 쇼오락",
        "144669651997322": "일일 드라마",
        "144669654288895": "월화 드라마",
        "144669897280300": "수목 드라마",
        "144669900244639": "특집 드라마",
        "144669902137414": "주말 드라마",
        "144669923585419": "다큐교양",
        "144669925321949": "뉴스시사",
        "144669927616705": "케이블 TV",
        "144669930151195": "종합편성채널",
        "145042266622593": "최신 스포츠"
    }