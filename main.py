from fastapi import FastAPI, File, UploadFile, Query, HTTPException
from fastapi.responses import Response, JSONResponse
from rembg import remove
from PIL import Image
import qrcode
import qrcode.image.svg
import io
import base64
import re

app = FastAPI(
    title="Image Utility API",
    description="Background Removal & QR Code Generator",
    version="1.0.0"
)


@app.get("/")
def root():
    return {"status": "ok", "endpoints": ["/remove-bg", "/qr/png", "/qr/svg", "/qr/base64"]}


# ── 배경 제거 ──────────────────────────────────────────────────
@app.post("/remove-bg")
async def remove_background(file: UploadFile = File(...)):
    """
    이미지에서 배경을 제거합니다.
    - Input: 이미지 파일 (jpg, png, webp)
    - Output: 배경 제거된 PNG (투명 배경)
    """
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(status_code=400, detail="jpg/png/webp만 지원합니다")

    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="파일 크기 10MB 초과")

    result = remove(data)
    return Response(content=result, media_type="image/png")


@app.post("/remove-bg/base64")
async def remove_background_base64(file: UploadFile = File(...)):
    """배경 제거 후 base64 JSON 반환"""
    data = await file.read()
    result = remove(data)
    encoded = base64.b64encode(result).decode()
    return JSONResponse({"image_base64": encoded, "format": "png"})


# ── QR코드 생성 ────────────────────────────────────────────────
@app.get("/qr/png")
def qr_png(
    data: str = Query(..., description="QR코드에 담을 텍스트 또는 URL"),
    size: int = Query(10, ge=1, le=40, description="박스 크기 (1-40)"),
    border: int = Query(4, ge=0, le=10, description="여백"),
    fg: str = Query("000000", description="전경색 HEX (예: 000000)"),
    bg: str = Query("ffffff", description="배경색 HEX (예: ffffff)"),
):
    """QR코드 PNG 이미지 반환"""
    qr = qrcode.QRCode(box_size=size, border=border)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(
        fill_color=f"#{fg}",
        back_color=f"#{bg}"
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


@app.get("/qr/svg")
def qr_svg(
    data: str = Query(..., description="QR코드에 담을 텍스트 또는 URL"),
    border: int = Query(4, ge=0, le=10),
):
    """QR코드 SVG 반환"""
    factory = qrcode.image.svg.SvgImage
    qr = qrcode.make(data, image_factory=factory, border=border)
    buf = io.BytesIO()
    qr.save(buf)
    return Response(content=buf.getvalue(), media_type="image/svg+xml")


@app.get("/qr/base64")
def qr_base64(
    data: str = Query(..., description="QR코드에 담을 텍스트 또는 URL"),
    size: int = Query(10, ge=1, le=40),
    fg: str = Query("000000"),
    bg: str = Query("ffffff"),
):
    """QR코드 base64 JSON 반환"""
    qr = qrcode.QRCode(box_size=size, border=4)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color=f"#{fg}", back_color=f"#{bg}")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode()
    return JSONResponse({"image_base64": encoded, "format": "png"})
