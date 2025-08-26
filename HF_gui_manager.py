import tkinter as tk
from tkinter import ttk, messagebox
import threading
from datetime import datetime
import sys

def create_main_window():
    """메인 윈도우 생성"""
    root = tk.Tk()
    root.title("Han Full Autobot V1.5")
    root.geometry("600x480+10+530")  # GUI 폭 증가: 570 → 650 (종료 버튼 공간 확보)
    root.resizable(True, True)
    
    # 윈도우 아이콘 설정 (선택사항)
    try:
        root.iconbitmap('hanbot.ico')
    except:
        pass
    
    return root

def setup_gui_components(root):
    """GUI 컴포넌트 설정"""
    # 메인 프레임
    main_frame = ttk.Frame(root, padding="10")
    main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    # 입력 섹션
    input_frame = create_input_section(main_frame)
    input_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
    
    # 제어 버튼 섹션
    control_frame = create_control_section(main_frame)
    control_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
    
    # 리스트 섹션
    list_frame = create_list_section(main_frame)
    list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
    
    # 상태 섹션
    status_frame = create_status_section(main_frame)
    status_frame.grid(row=3, column=0, sticky=(tk.W, tk.E))
    
    # 그리드 가중치 설정
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    main_frame.columnconfigure(0, weight=1)
    main_frame.rowconfigure(2, weight=1)
    
    return {
        'main_frame': main_frame,
        'input_frame': input_frame,
        'control_frame': control_frame,
        'list_frame': list_frame,
        'status_frame': status_frame
    }

def create_input_section(parent):
    """입력 섹션 생성"""
    frame = ttk.Frame(parent, padding="8")  # LabelFrame → Frame, 제목 제거
    
    # Target Name 입력
    ttk.Label(frame, text="Target Date:", font=('맑은 고딕', 10)).grid(row=0, column=0, sticky=tk.W, pady=2)
    target_entry = ttk.Entry(frame, width=40, font=('맑은 고딕', 10))
    target_entry.grid(row=0, column=1, padx=(8, 0), sticky=(tk.W, tk.E), pady=2)
    
    # 프레임 확장 설정
    frame.columnconfigure(1, weight=1)
    
    # 위젯 참조 저장
    frame.target_entry = target_entry
    
    return frame

def create_control_section(parent):
    """제어 버튼 섹션 생성"""
    frame = ttk.Frame(parent)
    
    # 버튼 생성 - 크기 조정 및 색상 적용
    start_btn = tk.Button(frame, text="Start", width=10, 
                         bg='#90EE90', fg='black', relief='raised',
                         font=('맑은 고딕', 9, 'bold'))  # 연한 연두색
    stop_btn = ttk.Button(frame, text="Stop", width=10, state='disabled')
    reset_btn = ttk.Button(frame, text="Reset", width=10)
    target_bbs_btn = tk.Button(frame, text="Target BBS", width=12,
                              bg='#B19CD9', fg='black', relief='raised',
                              font=('맑은 고딕', 9, 'bold'))  # 연한 청보라색
    exit_btn = ttk.Button(frame, text="종료", width=10, command=exit_program)  # 종료 버튼 추가
    
    # 상태 라벨
    status_label = ttk.Label(frame, text="상태: 대기중", foreground="blue", font=('맑은 고딕', 9))
    
    # 배치 - 간격 조정 (종료 버튼을 맨 오른쪽에 배치)
    start_btn.grid(row=0, column=0, padx=(0, 4))
    stop_btn.grid(row=0, column=1, padx=4)
    reset_btn.grid(row=0, column=2, padx=4)
    target_bbs_btn.grid(row=0, column=3, padx=4)
    status_label.grid(row=0, column=4, padx=(15, 15), sticky=tk.W)
    exit_btn.grid(row=0, column=5, padx=(15, 0))  # 종료 버튼을 맨 오른쪽에 배치
    
    # 위젯 참조 저장
    frame.start_btn = start_btn
    frame.stop_btn = stop_btn
    frame.reset_btn = reset_btn
    frame.target_bbs_btn = target_bbs_btn
    frame.exit_btn = exit_btn
    frame.status_label = status_label
    
    return frame

def create_list_section(parent):
    """리스트 섹션 생성"""
    frame = ttk.Frame(parent, padding="8")  # LabelFrame → Frame, 제목 제거
    
    # Treeview 생성 (테이블 형태) - 높이를 18로 확장
    columns = ('번호', '게시판', '제목', '요청시간')
    tree = ttk.Treeview(frame, columns=columns, show='headings', height=18)  # 15 → 18로 확장
    
    # 컬럼 설정 - No와 BBS 필드 확장
    tree.heading('번호', text='No')
    tree.heading('게시판', text='BBS')
    tree.heading('제목', text='Title')
    tree.heading('요청시간', text='Time')
    
    tree.column('번호', width=30, anchor='center')      # 20 → 30 (10픽셀 증가)
    tree.column('게시판', width=90, anchor='center')    # 80 → 90 (10픽셀 증가)  
    tree.column('제목', width=280, anchor='w')          # 280 (동일)
    tree.column('요청시간', width=140, anchor='center')  # 140 (동일)
    
    # 스크롤바 생성
    scrollbar = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    
    # 배치
    tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
    
    # 프레임 확장 설정
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    
    # 위젯 참조 저장
    frame.tree = tree
    frame.scrollbar = scrollbar
    
    return frame

def create_status_section(parent):
    """검색대상 게시판 섹션 생성"""
    frame = ttk.Frame(parent, padding="8")  # LabelFrame → Frame, 제목 제거
    
    # 상태 정보 라벨들
    info_text = tk.Text(frame, height=2, wrap=tk.WORD, state='disabled', 
                       background='#f0f0f0', font=('맑은 고딕', 9))
    
    info_scrollbar = ttk.Scrollbar(frame, orient='vertical', command=info_text.yview)
    info_text.configure(yscrollcommand=info_scrollbar.set)
    
    # 배치
    info_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    info_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
    
    # 프레임 확장 설정
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    
    # 위젯 참조 저장
    frame.info_text = info_text
    
    return frame

def exit_program():
    """프로그램 종료 함수"""
    if messagebox.askyesno("종료 확인", "정말로 프로그램을 종료하시겠습니까?"):
        print("🔴 프로그램 종료")
        try:
            # 모든 스레드 종료 및 리소스 정리
            import threading
            for thread in threading.enumerate():
                if thread != threading.current_thread():
                    try:
                        thread.join(timeout=1)
                    except:
                        pass
            
            # 프로그램 종료
            sys.exit(0)
        except:
            # 강제 종료
            import os
            os._exit(0)

def update_entry_list(list_frame, request_entry):
    """게시물 리스트 업데이트"""
    tree = list_frame.tree
    
    # 기존 항목 삭제
    for item in tree.get_children():
        tree.delete(item)
    
    # 전체 항목 표시 (최대 200개까지, 최신 순으로)
    display_entries = request_entry[-200:] if len(request_entry) > 200 else request_entry
    
    # 최신 항목이 위에 오도록 역순 정렬
    for i, entry in enumerate(reversed(display_entries), 1):
        title = entry.get('title', '')
        # 제목이 너무 길면 자르기 - 280px에 맞게 조정
        display_title = title[:50] + '...' if len(title) > 50 else title
        
        tree.insert('', 'end', values=(
            i,
            entry.get('bbs_name', ''),
            display_title,
            entry.get('request_time', '')
        ))
    
    # 자동 스크롤 (최신 항목이 보이도록)
    if tree.get_children():
        tree.see(tree.get_children()[0])

def update_status_info(status_frame, target_bbs_settings, setup_time=None):
    """검색대상 게시판 정보 업데이트"""
    info_text = status_frame.info_text
    
    info_text.config(state='normal')
    info_text.delete(1.0, tk.END)
    
    if target_bbs_settings:
        # 선택된 게시판 정보를 한 줄씩 표시
        status_lines = []
        
        for bbscode, info in target_bbs_settings.items():
            bbs_name = info['name']
            start_number = info['start_number']
            status_lines.append(f"{bbs_name}(시작:{start_number})")
        
        # 최대 3개씩 한 줄에 표시
        lines_per_row = 3
        display_lines = []
        
        for i in range(0, len(status_lines), lines_per_row):
            line_group = status_lines[i:i+lines_per_row]
            display_lines.append(" | ".join(line_group))
        
        status_message = "\n".join(display_lines)
        
        if setup_time:
            status_message += f"\n설정시간: {setup_time}"
        
    else:
        status_message = "Target BBS 버튼을 눌러 게시판을 설정해주세요."
    
    info_text.insert(1.0, status_message)
    info_text.config(state='disabled')

def set_button_states(control_frame, running=False):
    """버튼 상태 설정"""
    if running:
        control_frame.start_btn.config(state='disabled')
        control_frame.stop_btn.config(state='normal')
        control_frame.status_label.config(text="상태: 실행중", foreground="green")
    else:
        control_frame.start_btn.config(state='normal')
        control_frame.stop_btn.config(state='disabled')
        control_frame.status_label.config(text="상태: 대기중", foreground="blue")

def show_error_message(title, message):
    """에러 메시지 표시"""
    messagebox.showerror(title, message)

def show_info_message(title, message):
    """정보 메시지 표시"""
    messagebox.showinfo(title, message)

def show_warning_message(title, message):
    """경고 메시지 표시"""
    messagebox.showwarning(title, message)

def get_target_name_from_gui(input_frame):
    """GUI에서 target_name 가져오기"""
    return input_frame.target_entry.get().strip()

def set_target_name_to_gui(input_frame, target_name):
    """GUI에 target_name 설정"""
    input_frame.target_entry.delete(0, tk.END)
    input_frame.target_entry.insert(0, target_name)

def clear_target_name(input_frame):
    """target_name 입력 필드 클리어"""
    input_frame.target_entry.delete(0, tk.END)

def bind_button_events(frames, callbacks):
    """버튼 이벤트 바인딩"""
    control_frame = frames['control_frame']
    
    control_frame.start_btn.config(command=callbacks.get('start_callback'))
    control_frame.stop_btn.config(command=callbacks.get('stop_callback'))
    control_frame.reset_btn.config(command=callbacks.get('reset_callback'))
    control_frame.target_bbs_btn.config(command=callbacks.get('target_bbs_callback'))
    # 종료 버튼은 이미 command가 설정되어 있으므로 추가 바인딩 불필요

def safe_gui_update(func, *args, **kwargs):
    """스레드 안전한 GUI 업데이트"""
    def wrapper():
        try:
            func(*args, **kwargs)
        except Exception as e:
            print(f"❌ GUI 업데이트 오류: {e}")
    
    return wrapper

def create_context_menu(tree):
    """트리뷰 우클릭 컨텍스트 메뉴 생성"""
    context_menu = tk.Menu(tree, tearoff=0)
    
    def copy_title():
        """선택된 항목의 제목 복사"""
        try:
            selection = tree.selection()
            if selection:
                item = tree.item(selection[0])
                title = item['values'][2]  # 제목 컬럼
                tree.clipboard_clear()
                tree.clipboard_append(title)
                print(f"📋 제목 복사됨: {title}")
        except Exception as e:
            print(f"❌ 제목 복사 실패: {e}")
    
    def copy_url():
        """선택된 항목의 URL 복사 (실제 구현시 URL 정보 필요)"""
        try:
            selection = tree.selection()
            if selection:
                # URL 정보가 있다면 복사
                print("📋 URL 복사 기능 (구현 필요)")
        except Exception as e:
            print(f"❌ URL 복사 실패: {e}")
    
    context_menu.add_command(label="제목 복사", command=copy_title)
    context_menu.add_command(label="URL 복사", command=copy_url)
    
    def show_context_menu(event):
        """컨텍스트 메뉴 표시"""
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
    
    tree.bind("<Button-3>", show_context_menu)  # 우클릭
    
    return context_menu