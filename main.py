# uvicorn main:app --reload --host 0.0.0.0 --port 8000
# ngrok http 8000
# main.py
from fastapi import FastAPI, UploadFile

from analyzer import analyze_receipt_text
from services.clova_ocr import call_clova_ocr, clova_json_to_text

app = FastAPI()


@app.post("/upload")
async def upload_receipt(file: UploadFile):
    image_bytes = await file.read()

    # 1 클로바 호출
    ocr_json = call_clova_ocr(image_bytes)

    # 2 JSON → 텍스트 변환
    ocr_text = clova_json_to_text(ocr_json)

    # 3 텍스트 분석
    analysis = analyze_receipt_text(ocr_text)

    return {
        "ocr_text": ocr_text,
        "analysis": analysis
    }
