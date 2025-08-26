import tkinter as tk
from tkinter import ttk, messagebox

class TargetBBSDialog:
    """타겟 게시판 설정 다이얼로그"""
    
    def __init__(self, parent, current_settings=None):
        self.parent = parent
        self.result = None
        self.dialog = None
        
        # 17개 주요 게시판 목록 (HiddenFile, World 제외)
        self.bbs_list = [
            {"name": "HD 쇼오락", "bbscode": "145104993547444"},
            {"name": "HD 드라마", "bbscode": "145104994276825"},
            {"name": "HD 케이블", "bbscode": "145337918951283"},
            {"name": "HD 종합편성", "bbscode": "145355175319173"},
            {"name": "HD 다큐/시사", "bbscode": "145105209664963"},
            {"name": "HD EBS", "bbscode": "145338153162491"},
            {"name": "방영중 쇼오락", "bbscode": "144669643532633"},
            {"name": "일일 드라마", "bbscode": "144669651997322"},
            {"name": "월화 드라마", "bbscode": "144669654288895"},
            {"name": "수목 드라마", "bbscode": "144669897280300"},
            {"name": "특집 드라마", "bbscode": "144669900244639"},
            {"name": "주말 드라마", "bbscode": "144669902137414"},
            {"name": "다큐/교양", "bbscode": "144669923585419"},
            {"name": "뉴스/시사", "bbscode": "144669925321949"},
            {"name": "케이블 TV", "bbscode": "144669927616705"},
            {"name": "종합편성채널", "bbscode": "144669930151195"},
            {"name": "최신 스포츠", "bbscode": "145042266622593"}
        ]
        
        self.current_settings = current_settings or {}
        self.start_entries = {}
        
    def show(self):
        """다이얼로그 표시"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("Target BBS 설정")
        self.dialog.geometry("400x480")  # 크기 조정: 550 → 480
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 다이얼로그 중앙 배치
        self.center_dialog()
        
        self.create_widgets()
        
        # ESC 키로 취소
        self.dialog.bind('<Escape>', lambda e: self.cancel())
        
        # 결과 대기
        self.dialog.wait_window()
        return self.result
    
    def center_dialog(self):
        """다이얼로그를 부모 창 중앙에 배치"""
        try:
            parent_x = self.parent.winfo_rootx()
            parent_y = self.parent.winfo_rooty()
            parent_width = self.parent.winfo_width()
            parent_height = self.parent.winfo_height()
            
            dialog_width = 400
            dialog_height = 480  # 크기 조정: 550 → 480
            
            x = parent_x + (parent_width - dialog_width) // 2
            y = parent_y + (parent_height - dialog_height) // 2
            
            self.dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        except:
            # 부모 창 정보를 가져올 수 없으면 화면 중앙에 배치
            self.dialog.geometry("400x480+300+200")  # 크기 조정: 550 → 480
    
    def create_widgets(self):
        """위젯 생성"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 스크롤 가능한 프레임
        self.create_scrollable_list(main_frame)
        
        # 버튼 프레임
        self.create_button_frame(main_frame)
    
    def create_scrollable_list(self, parent):
        """스크롤 가능한 게시판 목록 생성"""
        list_frame = ttk.Frame(parent)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))  # 아래쪽 여백을 15px로 설정
        
        # 캔버스와 스크롤바
        canvas = tk.Canvas(list_frame, height=380)  # 높이 조정: 450 → 380
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 마우스 휠 바인딩
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind("<MouseWheel>", _on_mousewheel)
        
        # 헤더
        self.create_header(scrollable_frame)
        
        # 구분선
        separator = ttk.Separator(scrollable_frame, orient='horizontal')
        separator.pack(fill=tk.X, pady=5)
        
        # 게시판 목록
        for bbs in self.bbs_list:
            self.create_bbs_row(scrollable_frame, bbs)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_header(self, parent):
        """헤더 생성"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 헤더 라벨들
        ttk.Label(header_frame, text="게시판명", width=18, anchor='w',
                 font=('맑은 고딕', 9, 'bold')).pack(side=tk.LEFT)
        ttk.Label(header_frame, text="시작번호", width=12, anchor='center',
                 font=('맑은 고딕', 9, 'bold')).pack(side=tk.LEFT, padx=(10, 0))
    
    def create_bbs_row(self, parent, bbs):
        """게시판 행 생성"""
        row_frame = ttk.Frame(parent)
        row_frame.pack(fill=tk.X, pady=1)
        
        bbscode = bbs['bbscode']
        
        # 게시판명
        name_label = ttk.Label(row_frame, text=bbs['name'], width=18, anchor='w')
        name_label.pack(side=tk.LEFT)
        
        # 시작번호 입력
        start_entry = ttk.Entry(row_frame, width=12, justify='center',
                               validate='key')
        start_entry['validatecommand'] = (self.dialog.register(self.validate_number), '%P')
        start_entry.pack(side=tk.LEFT, padx=(10, 0))
        
        # 기존 설정 복원
        if bbscode in self.current_settings:
            start_number = self.current_settings[bbscode].get('start_number', 0)
            if start_number > 0:
                start_entry.insert(0, str(start_number))
        
        self.start_entries[bbscode] = start_entry
    
    def create_button_frame(self, parent):
        """버튼 프레임 생성"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X)
        
        # 왼쪽: 전체 해제 버튼
        left_frame = ttk.Frame(button_frame)
        left_frame.pack(side=tk.LEFT)
        
        ttk.Button(left_frame, text="전체해제", command=self.clear_all, 
                  width=12).pack(side=tk.LEFT)
        
        # 중앙: 상태 정보
        status_frame = ttk.Frame(button_frame)
        status_frame.pack(side=tk.LEFT, expand=True, padx=(20, 0))
        
        self.status_label = ttk.Label(status_frame, text="", foreground='blue')
        self.status_label.pack()
        
        # 오른쪽: 완료/취소 버튼
        right_frame = ttk.Frame(button_frame)
        right_frame.pack(side=tk.RIGHT)
        
        ttk.Button(right_frame, text="취소", command=self.cancel, 
                  width=10).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(right_frame, text="완료", command=self.confirm, 
                  width=10).pack(side=tk.LEFT)
        
        # 상태 업데이트를 위한 입력 필드 변경 감지
        for entry in self.start_entries.values():
            entry.bind('<KeyRelease>', lambda e: self.update_status())
        
        # 초기 상태 업데이트
        self.update_status()
    
    def validate_number(self, value):
        """숫자 입력 검증"""
        if value == "":
            return True
        try:
            num = int(value)
            return num >= 0  # 0 이상의 정수만 허용
        except ValueError:
            return False
    
    def clear_all(self):
        """전체 해제"""
        for entry in self.start_entries.values():
            entry.delete(0, tk.END)
        self.update_status()
    
    def update_status(self):
        """상태 정보 업데이트"""
        selected_count = 0
        for entry in self.start_entries.values():
            if entry.get().strip():
                selected_count += 1
        
        if selected_count > 0:
            self.status_label.config(text=f"선택된 게시판: {selected_count}개")
        else:
            self.status_label.config(text="시작번호를 입력하면 자동 선택됩니다")
    
    def confirm(self):
        """완료 버튼 처리"""
        result = {}
        selected_count = 0
        
        for bbs in self.bbs_list:
            bbscode = bbs['bbscode']
            start_number_str = self.start_entries[bbscode].get().strip()
            
            # 시작번호가 입력된 게시판만 선택
            if start_number_str:
                selected_count += 1
                result[bbscode] = {
                    'name': bbs['name'],
                    'url': f"http://bbs.hanindisk.com/club/basic/bbs.php?clubid=bullseye&bbscode={bbscode}",
                    'start_number': int(start_number_str)
                }
        
        if selected_count == 0:
            messagebox.showwarning("선택 오류", "최소 1개 이상의 게시판에 시작번호를 입력해주세요.")
            return
        
        # 확인 메시지 없이 바로 적용
        self.result = result
        self.dialog.destroy()
    
    def cancel(self):
        """취소 버튼 처리"""
        self.result = None
        self.dialog.destroy()

def show_target_bbs_dialog(parent, current_settings=None):
    """타겟 게시판 설정 다이얼로그 표시
    
    Args:
        parent: 부모 윈도우
        current_settings: 현재 설정 (dict)
        
    Returns:
        dict: 선택된 게시판 설정 또는 None (취소시)
    """
    dialog = TargetBBSDialog(parent, current_settings)
    return dialog.show()