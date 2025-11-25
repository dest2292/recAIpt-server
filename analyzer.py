import re

def analyze_receipt_text(text: str):
    """
    영수증 텍스트 분석 (YY/MM/DD 날짜 포맷 지원 추가)
    """
    print("="*50)
    print("[DEBUG] 네이버가 읽은 원본 텍스트:")
    print(text)
    print("="*50)

    lines = text.split('\n')
    
    store_name = "가게 불명"
    date_str = "2025-01-01"
    total_amount = 0
    items = []

    # ==========================================
    # A. 가게 이름 추출
    # ==========================================
    found_store = False
    # 1. 키워드 검색
    for line in lines[:15]:
        clean = line.replace(" ", "")
        if "상호" in clean:
            # "상호: 희망찬약국  대표: ..." 같은 줄에서 상호만 자르기
            parts = line.split("상호")
            if len(parts) > 1:
                temp = parts[-1].replace(":", "").strip()
                # 뒤에 '대표', '사업자' 등이 나오면 그 앞까지만 상호로 씀
                store_name = re.split(r'\s{2,}|대표|사업자|TEL', temp)[0].strip()
                found_store = True
                break
        if "[매장명]" in clean:
            store_name = line.split("]")[-1].strip()
            found_store = True
            break
        if "가맹점명" in clean:
             store_name = line.split("명")[-1].replace(":", "").strip()
             found_store = True
             break

    # 2. 상단 라인 분석
    if not found_store:
        ignore_titles = ["영수증", "매출전표", "신용카드", "취소", "고객용", "주문번호", "배달주문서", "카드승인", "승인", "체크카드"]
        candidate_lines = []
        for line in lines[:5]:
            clean = line.strip()
            clean_ns = clean.replace(" ", "")
            if clean and not any(x in clean_ns for x in ignore_titles):
                if not re.search(r'\d{2,3}-\d{3,4}-\d{4}', clean) and not re.search(r'20\d{2}', clean):
                    candidate_lines.append(clean)
        
        if candidate_lines:
            if len(candidate_lines[0]) < 5 and len(candidate_lines) > 1:
                store_name = candidate_lines[0] + " " + candidate_lines[1]
            else:
                store_name = candidate_lines[0]
    
    store_name = re.split(r'[/(\d]', store_name)[0].strip()


    # ==========================================
    # B. 날짜 추출 (만능 포맷 지원)
    # ==========================================
    # 다양한 날짜 패턴 정의 (우선순위 순서)
    date_patterns = [
        # 1. YYYY-MM-DD (구분자: -, ., /, 공백) - 예: 2025-11-23
        r'(20\d{2})[\s\.\-/]+([01]?\d)[\s\.\-/]+([0-3]?\d)',
        
        # 2. YYYY년 MM월 DD일 (한글) - 예: 2025년 11월 23일
        r'(20\d{2})\s*년\s*([01]?\d)\s*월\s*([0-3]?\d)\s*일',
        
        # 3. MM/DD/YYYY (미국식, 코스트코) - 예: 11/23/2025
        r'([01]?\d)[\s\.\-/]+([0-3]?\d)[\s\.\-/]+(20\d{2})',
        
        # 4. YY-MM-DD (2자리 연도) - 예: 25/11/23
        # (주의: 앞뒤에 다른 숫자가 없어야 함)
        r'\b(\d{2})[\s\.\-/]+([01]?\d)[\s\.\-/]+([0-3]?\d)\b'
    ]

    found_year = ""
    found_month = ""
    found_day = ""

    for pattern in date_patterns:
        match = re.search(pattern, text)
        if match:
            # 패턴별로 그룹 순서가 다름을 처리
            if pattern == date_patterns[2]: # 미국식 (MM, DD, YYYY)
                found_year = match.group(3)
                found_month = match.group(1)
                found_day = match.group(2)
            else: # 그 외 (YYYY, MM, DD) 또는 (YY, MM, DD)
                found_year = match.group(1)
                found_month = match.group(2)
                found_day = match.group(3)
            
            # 연도가 2자리(YY)면 앞에 20 붙이기
            if len(found_year) == 2:
                found_year = "20" + found_year
            
            # 월, 일이 한 자리면 앞에 0 붙이기 (1 -> 01)
            found_month = found_month.zfill(2)
            found_day = found_day.zfill(2)
            
            # 유효성 검사 (월은 1~12, 일은 1~31)
            if 1 <= int(found_month) <= 12 and 1 <= int(found_day) <= 31:
                date_str = f"{found_year}-{found_month}-{found_day}"
                break # 유효한 날짜를 찾으면 즉시 종료


    # ==========================================
    # C. 총액 추출 (수량/단가 함정 회피 버전)
    # ==========================================
    # 1. 강력한 키워드 (이게 있으면 무조건 정답일 확률 높음)
    strong_keywords = ["받을금액", "받은금액", "승인금액", "결제금액", "합계금액", "신용카드"]
    # 2. 일반 키워드
    normal_keywords = ["합계", "총액", "총판매액", "금액"] # '금액'은 위험할 수 있으니 뒤로 뺌
    
    found_amount = 0
    
    # [전략 1] 강력한 키워드가 있는 줄부터 먼저 뒤집니다.
    for line in reversed(lines):
        clean_line = line.replace(" ", "")
        
        # 날짜/시간 줄 제외 (2025...)
        if "2025" in clean_line or ":" in clean_line: continue

        if any(k in clean_line for k in strong_keywords):
            nums = re.findall(r'[\d,]+', line)
            if nums:
                try:
                    # 맨 뒤 숫자를 금액으로
                    val_str = nums[-1].replace(',', '')
                    # 소수점(.)이 있으면 수량일 확률 높음 -> 제외! (예: 30.960)
                    if '.' in val_str: continue
                    
                    val = int(val_str)
                    if val > 0:
                        found_amount = val
                        break # 찾았으면 즉시 종료
                except: continue
    
    # [전략 2] 못 찾았으면 일반 키워드 검색
    if found_amount == 0:
        for line in reversed(lines):
            clean_line = line.replace(" ", "")
            if "2025" in clean_line or ":" in clean_line: continue

            if any(k in clean_line for k in normal_keywords):
                nums = re.findall(r'[\d,]+', line)
                if nums:
                    try:
                        val_str = nums[-1].replace(',', '')
                        if '.' in val_str: continue # 소수점 제외
                        
                        val = int(val_str)
                        if val > 0:
                            found_amount = val
                            break
                    except: continue

    # [전략 3] 그래도 없으면, 전체에서 가장 큰 숫자 (비상 대책)
    if found_amount == 0:
        max_val = 0
        for line in lines:
            if "2025" in line or "-" in line: continue
            # 사업자번호 등 긴 숫자 제외
            if re.search(r'\d{3}-\d{2}-\d{5}', line): continue
            
            nums = re.findall(r'[\d,]+', line)
            for n in nums:
                try:
                    if '.' in n: continue # 소수점 제외
                    v = int(n.replace(',', ''))
                    # 100원 ~ 1000만원 사이 최대값
                    if 100 < v < 10000000 and v > max_val:
                        max_val = v
                except: pass
        found_amount = max_val

    total_amount = found_amount


    # ==========================================
    # D. 상세 품목 추출
    # ==========================================
    ignore_keywords = ["합계", "매장", "대표", "TEL", "사업자", "카드", "부가세", "반품", "일시", "주소", "영수증", "판매", "전표", "결제", "할인", "면세", "과세", "받을", "받은", "거스름", "내역", "세액", "가맹", "문의", "감사", "주문", "번호", "승인", "매입", "잔돈", "포인트", "CASHIER", "MEMBER", "쿠폰", "교환", "환불", "에누리", "행사", "ITEM", "QTY", "AMT", "상품명", "단가", "수량", "금액", "구매", "소계", "배달", "요청", "연락"]
    
    addr_keywords = ["서울", "경기", "대전", "대구", "부산", "광주", "인천", "울산", "세종", "시", "군", "구", "읍", "면", "동", "대로", "길", "로"]

    pending_name = "" 

    for line in lines:
        clean = line.strip()
        clean_ns = clean.replace(" ", "")
        if not clean: continue
        
        if any(k in clean_ns for k in ignore_keywords): 
            pending_name = ""; continue
        
        if any(k in line for k in addr_keywords) and re.search(r'[로길동구]\s*\d+', line):
            pending_name = ""; continue
            
        if re.search(r'\d{2,4}[-/.년]\s*\d{1,2}[-/.월]', line): 
            pending_name = ""; continue

        parts = clean.split()
        price = 0
        has_price = False
        
        try:
            if parts:
                last_token = parts[-1].replace(',', '').replace('원', '')
                clean_token = re.sub(r'[^\d]+$', '', last_token)
                if clean_token.isdigit():
                    price = int(clean_token)
                    if 0 < price <= total_amount + 1000: has_price = True
                    if price > 5000000: has_price = False
        except: pass

        if has_price:
            temp_parts = parts[:-1]
            while temp_parts:
                token = temp_parts[-1].replace(',', '').replace('x', '')
                if re.match(r'^[\d*]+$', token): temp_parts.pop()
                else: break
            
            name = " ".join(temp_parts).strip()
            if pending_name:
                if not name: name = pending_name
                else:
                    if not re.match(r'^[\d]+$', name.replace(" ","")): name = pending_name 
                pending_name = ""
            name = re.sub(r'^[\d*]+\s+', '', name)
            if len(name) > 1 and not name.replace(" ","").isdigit():
                 items.append({"name": name, "price": price})
        else:
            if len(clean) > 1 and not clean.replace(" ","").isdigit():
                 if re.search(r'[가-힣a-zA-Z]', clean):
                     pending_name = clean

    print(f"[DEBUG] 분석 결과 -> 가게: {store_name}, 날짜: {date_str}, 총액: {total_amount}, 품목수: {len(items)}")

    return {
        "store_name": store_name,
        "date": date_str,
        "total_price": total_amount, 
        "items": items, 
        "raw_text": text 
    }