import requests
import uuid
import time
import os
import json
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 환경변수 가져오기
CLOVA_API_URL = os.getenv("CLOVA_API_URL")
SECRET_KEY = os.getenv("CLOVA_SECRET_KEY")

def call_clova_ocr(image_bytes: bytes):
    """클로바 OCR API 호출"""
    
    # 1. 키 확인 (디버깅)
    if not CLOVA_API_URL or not SECRET_KEY:
        print(f"[오류] .env 파일에서 키를 못 가져왔습니다!")
        print(f"URL: {CLOVA_API_URL}, KEY: {SECRET_KEY}")
        raise ValueError("환경변수 설정 오류")

    request_json = {
        'version': 'V2',
        'requestId': str(uuid.uuid4()),
        'timestamp': int(time.time() * 1000),
        'images': [
            {'format': 'jpg', 'name': 'receipt'}
        ]
    }

    files = {
        'file': ('receipt.jpg', image_bytes, 'image/jpeg')
    }

    headers = {
        "X-OCR-SECRET": SECRET_KEY
    }

    print(">> 네이버 서버로 요청 보냄...")
    
    try:
        response = requests.post(
            CLOVA_API_URL,
            headers=headers,
            data={'message': json.dumps(request_json)}, # json.dumps 사용
            files=files,
            timeout=30 
        )
        
        # 2. 네이버 응답 원본 출력 (디버깅 핵심!)
        print("<<" * 20)
        print(f"[네이버 응답 상태코드]: {response.status_code}")
        # print(f"[네이버 응답 원본]: {response.text[:500]}...") # 너무 길면 500자만
        print("<<" * 20)

        return response.json()
        
    except Exception as e:
        print(f"[API 호출 중 치명적 오류]: {e}")
        return {}


def clova_json_to_text(result_json):
    """클로바 OCR JSON → 텍스트 변환 (디버깅 포함)"""
    text_buffer = ""

    # 3. 응답 데이터 구조 확인
    if "images" not in result_json:
        print("[경고] 응답 JSON에 'images' 키가 없습니다. (인식 실패 또는 에러)")
        return ""
    
    images_list = result_json.get('images', [])
    if not images_list:
        print("[경고] images 리스트가 비어있습니다.")
        return ""
        
    first_image = images_list[0]
    if first_image.get('inferResult') != 'SUCCESS':
         print(f"[경고] 네이버 인식 실패. 메시지: {first_image.get('message')}")
    
    # 4. 텍스트 추출
    fields = first_image.get('fields', [])
    print(f">> 추출된 텍스트 덩어리 개수: {len(fields)}")

    for field in fields:
        text = field.get('inferText', '')
        if field.get('lineBreak', False):
            text_buffer += text + "\n"
        else:
            text_buffer += text + " "

    return text_buffer