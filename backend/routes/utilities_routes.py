"""
Utilities API Routes - File Converters
"""
import os
import tempfile
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from backend.services.utilities_service import UtilitiesService, OUTPUT_DIR

router = APIRouter(prefix="/api/utilities", tags=["Utilities"])

UPLOAD_DIR = Path(tempfile.gettempdir()) / "QCS_Uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


async def save_upload(file: UploadFile) -> str:
    """Save uploaded file and return path"""
    file_path = UPLOAD_DIR / file.filename
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    return str(file_path)


# === AUDIO ROUTES ===
@router.post("/convert/audio/mp3")
async def convert_to_mp3(file: UploadFile = File(...), bitrate: str = Form("192k")):
    """Convert audio file to MP3"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_audio_to_mp3(input_path, bitrate)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === VIDEO ROUTES ===
@router.post("/convert/video/mp4")
async def convert_to_mp4(file: UploadFile = File(...), quality: str = Form("medium")):
    """Convert video file to MP4"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_video_to_mp4(input_path, quality)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/gif/mp4")
async def convert_gif_to_mp4(file: UploadFile = File(...)):
    """Convert GIF to MP4"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_gif_to_mp4(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === IMAGE ROUTES ===
@router.post("/convert/image/png-to-jpg")
async def convert_png_to_jpg(file: UploadFile = File(...), quality: int = Form(90)):
    """Convert PNG to JPG"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_png_to_jpg(input_path, quality)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/image/jpg-to-png")
async def convert_jpg_to_png(file: UploadFile = File(...)):
    """Convert JPG to PNG"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_jpg_to_png(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/image/svg-to-png")
async def convert_svg_to_png(file: UploadFile = File(...), width: int = Form(1024)):
    """Convert SVG to PNG"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_svg_to_png(input_path, width)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === DOCUMENT ROUTES ===
@router.post("/convert/doc/docx-to-pdf")
async def convert_docx_to_pdf(file: UploadFile = File(...)):
    """Convert DOCX to PDF"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_docx_to_pdf(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/doc/xlsx-to-csv")
async def convert_xlsx_to_csv(file: UploadFile = File(...)):
    """Convert XLSX to CSV"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_xlsx_to_csv(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/doc/pptx-to-pdf")
async def convert_pptx_to_pdf(file: UploadFile = File(...)):
    """Convert PPTX to PDF"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_pptx_to_pdf(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/doc/txt-to-pdf")
async def convert_txt_to_pdf(file: UploadFile = File(...)):
    """Convert TXT to PDF"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_txt_to_pdf(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === PDF ROUTES ===
@router.post("/convert/pdf/to-images")
async def convert_pdf_to_images(file: UploadFile = File(...), format: str = Form("png"), dpi: int = Form(200)):
    """Convert PDF to images"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_pdf_to_images(input_path, format, dpi)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/convert/pdf/to-docx")
async def convert_pdf_to_docx(file: UploadFile = File(...)):
    """Convert PDF to DOCX"""
    try:
        input_path = await save_upload(file)
        result = UtilitiesService.convert_pdf_to_docx(input_path)
        os.unlink(input_path)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === VIDEO URL TO MP3 ===
@router.post("/convert/url/to-mp3")
async def convert_url_to_mp3(url: str = Form(...), bitrate: str = Form("192")):
    """Download video from URL and convert to MP3"""
    try:
        result = UtilitiesService.convert_video_url_to_mp3(url, bitrate)
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === UTILITY ROUTES ===
@router.get("/files")
async def list_files():
    """List converted files"""
    return UtilitiesService.list_converted_files()


@router.delete("/files")
async def clear_files():
    """Clear all converted files"""
    return UtilitiesService.clear_converted_files()


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download a converted file"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado")
    return FileResponse(path=str(file_path), filename=filename, media_type="application/octet-stream")


@router.get("/dependencies")
async def check_dependencies():
    """Check available dependencies"""
    return UtilitiesService.check_dependencies()


@router.get("/output-dir")
async def get_output_dir():
    """Get output directory path"""
    return {"path": UtilitiesService.get_output_dir()}
