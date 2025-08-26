from datetime import datetime, timedelta

def compute_rollover_keywords(target_date_str: str, rollover_until_hour: int = 12):
    """
    자동 날짜 롤오버 기능
    - 오전 2시 이후부터는 다음날 키워드도 자동 추가
    - 예: 250817 입력 → 8/18 오전 2시 이후부터 ['250817', '250818'] 검색
    
    Args:
        target_date_str: 'YYMMDD' 형식 날짜 (예: '250817')
        rollover_until_hour: 다음날 몇 시까지 롤오버 유지 (기본 12시)
    
    Returns:
        list: 검색할 날짜 키워드 목록
    """
    keywords = [target_date_str]
    
    print(f"🕐 자동 롤오버 체크 시작")
    print(f"   입력된 기준일자: {target_date_str}")
    print(f"   롤오버 유지시간: 오전 {rollover_until_hour}시까지")
    
    try:
        # YYMMDD를 YYYY-MM-DD로 파싱 (2000년대 기준)
        if len(target_date_str) == 6 and target_date_str.isdigit():
            year_part = int(target_date_str[:2])
            # 00-50은 2000년대, 51-99는 1900년대로 해석
            if year_part <= 50:
                base_date = datetime.strptime("20" + target_date_str, "%Y%m%d").date()
            else:
                base_date = datetime.strptime("19" + target_date_str, "%Y%m%d").date()
        else:
            # 다른 형식이면 기존 방식 사용
            base_date = datetime.strptime(target_date_str, "%y%m%d").date()
        
        now = datetime.now()
        current_date = now.date()
        current_hour = now.hour
        
        print(f"   파싱된 기준일: {base_date}")
        print(f"   현재 시간: {now.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 핵심 로직: 현재가 기준일 다음날 새벽 2시 이후인가?
        next_day = base_date + timedelta(days=1)
        
        # 조건 1: 현재가 기준일 다음날이고, 오전 2시 이후라면 계속 롤오버 유지
        if (current_date == next_day and current_hour >= 2):
            
            next_str = next_day.strftime("%y%m%d")
            keywords.append(next_str)
            print(f"   ✅ 롤오버 조건 만족!")
            print(f"      - 다음날({next_day}) 새벽 2시 이후")
            print(f"      - 현재 {current_hour}시 (2시 이후 계속 유지)")
            print(f"      - 추가 키워드: {next_str}")
        
        # 조건 2: 현재가 기준일 다음날 새벽 2시 이전
        elif (current_date == next_day and current_hour < 2):
            print(f"   🌙 아직 새벽 2시 이전 (현재 {current_hour}시)")
            print(f"      - 다음날 키워드 추가하지 않음")
        
        # 조건 3: 현재가 기준일과 같은 날
        elif current_date == base_date:
            print(f"   📅 아직 기준일 당일")
            print(f"      - 다음날 키워드 추가하지 않음")
        
        # 조건 4: 현재가 기준일보다 이전
        elif current_date < base_date:
            print(f"   ⚠️ 현재가 기준일보다 이전")
            print(f"      - 다음날 키워드 추가하지 않음")
        
        # 조건 5: 현재가 기준일로부터 2일 이상 지남
        else:
            days_passed = (current_date - base_date).days
            print(f"   📆 기준일로부터 {days_passed}일 경과")
            print(f"      - 기준일 검색은 계속 유지")
        
        print(f"   🎯 최종 검색 키워드: {keywords}")
        
    except Exception as e:
        print(f"   ❌ 날짜 처리 오류: {e}")
        print(f"      - 기본 키워드만 사용: {keywords}")
    
    return keywords


def title_matches_target_dates(title_text: str, target_date_str: str, rollover_until_hour: int = 12) -> bool:
    """
    게시물 제목이 자동 롤오버된 날짜 키워드들과 매칭되는지 검사
    
    Args:
        title_text: 게시물 제목
        target_date_str: 기준 날짜 ('YYMMDD')
        rollover_until_hour: 롤오버 유지 시간
    
    Returns:
        bool: 매칭되면 True
    """
    if not title_text:
        return False
    
    try:
        # 자동 롤오버 키워드 생성
        keywords = compute_rollover_keywords(target_date_str, rollover_until_hour)
        
        # 대소문자 구분 없이 검색
        title_lower = title_text.lower()
        
        for keyword in keywords:
            if keyword in title_lower or keyword in title_text:
                print(f"   ✅ 제목 매칭 성공: '{keyword}' in '{title_text[:50]}...'")
                return True
        
        # 매칭 실패시 디버깅 정보
        print(f"   ❌ 제목 매칭 실패")
        print(f"      제목: {title_text[:50]}...")
        print(f"      키워드: {keywords}")
        return False
        
    except Exception as e:
        print(f"   ❌ 매칭 검사 오류: {e}")
        # 오류시 기본 매칭 사용
        return target_date_str in title_text
    