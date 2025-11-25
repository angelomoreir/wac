"""
Utilities Service - Media, Documents and Image Converters
"""
import os
import subprocess
import tempfile
import shutil
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from loguru import logger

OUTPUT_DIR = Path(os.environ.get('TEMP', tempfile.gettempdir())) / "QCS_Conversions"
OUTPUT_DIR.mkdir(exist_ok=True)


def get_ffmpeg_path() -> Optional[str]:
    """Find FFmpeg executable path"""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    
    # Try imageio-ffmpeg package
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass
    
    common_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for path in common_paths:
        if os.path.exists(path):
            return path
    return None


class UtilitiesService:
    """Service for file conversion utilities"""
    
    @staticmethod
    def _format_size(size_bytes: int) -> str:
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"
    
    # === AUDIO CONVERTERS ===
    @staticmethod
    def convert_audio_to_mp3(input_path: str, bitrate: str = "192k") -> Dict[str, Any]:
        """Convert audio file to MP3 format"""
        try:
            ffmpeg = get_ffmpeg_path()
            if not ffmpeg:
                return {"success": False, "error": "FFmpeg não encontrado. Instale em ffmpeg.org"}
            
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.mp3"
            output_path = OUTPUT_DIR / output_name
            
            cmd = [ffmpeg, "-i", str(input_file), "-vn", "-acodec", "libmp3lame",
                   "-ab", bitrate, "-y", str(output_path)]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0 and output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": result.stderr or "Erro na conversão"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === VIDEO CONVERTERS ===
    @staticmethod
    def convert_video_to_mp4(input_path: str, quality: str = "medium") -> Dict[str, Any]:
        """Convert video file to MP4 format"""
        try:
            ffmpeg = get_ffmpeg_path()
            if not ffmpeg:
                return {"success": False, "error": "FFmpeg não encontrado. Instale em ffmpeg.org"}
            
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.mp4"
            output_path = OUTPUT_DIR / output_name
            crf = {"low": "28", "medium": "23", "high": "18"}.get(quality, "23")
            
            cmd = [ffmpeg, "-i", str(input_file), "-c:v", "libx264", "-preset", "medium",
                   "-crf", crf, "-c:a", "aac", "-b:a", "128k", "-y", str(output_path)]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            
            if result.returncode == 0 and output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": result.stderr or "Erro na conversão"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_gif_to_mp4(input_path: str) -> Dict[str, Any]:
        """Convert GIF to MP4"""
        try:
            ffmpeg = get_ffmpeg_path()
            if not ffmpeg:
                return {"success": False, "error": "FFmpeg não encontrado"}
            
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.mp4"
            output_path = OUTPUT_DIR / output_name
            
            cmd = [ffmpeg, "-i", str(input_file), "-movflags", "faststart",
                   "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                   "-y", str(output_path)]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0 and output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": result.stderr or "Erro na conversão"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === IMAGE CONVERTERS ===
    @staticmethod
    def convert_png_to_jpg(input_path: str, quality: int = 90) -> Dict[str, Any]:
        """Convert PNG to JPG"""
        try:
            from PIL import Image
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.jpg"
            output_path = OUTPUT_DIR / output_name
            
            with Image.open(input_file) as img:
                if img.mode in ('RGBA', 'LA', 'P'):
                    bg = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    bg.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = bg
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                img.save(output_path, 'JPEG', quality=quality, optimize=True)
            
            return {"success": True, "output_path": str(output_path), "output_name": output_name,
                    "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
        except ImportError:
            return {"success": False, "error": "Pillow não instalado: pip install Pillow"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_jpg_to_png(input_path: str) -> Dict[str, Any]:
        """Convert JPG to PNG"""
        try:
            from PIL import Image
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.png"
            output_path = OUTPUT_DIR / output_name
            
            with Image.open(input_file) as img:
                img.save(output_path, 'PNG', optimize=True)
            
            return {"success": True, "output_path": str(output_path), "output_name": output_name,
                    "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
        except ImportError:
            return {"success": False, "error": "Pillow não instalado: pip install Pillow"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_svg_to_png(input_path: str, width: int = 1024) -> Dict[str, Any]:
        """Convert SVG to PNG"""
        try:
            import cairosvg
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.png"
            output_path = OUTPUT_DIR / output_name
            cairosvg.svg2png(url=str(input_file), write_to=str(output_path), output_width=width)
            
            return {"success": True, "output_path": str(output_path), "output_name": output_name,
                    "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
        except ImportError:
            return {"success": False, "error": "cairosvg não instalado: pip install cairosvg"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === DOCUMENT CONVERTERS ===
    @staticmethod
    def convert_docx_to_pdf(input_path: str) -> Dict[str, Any]:
        """Convert DOCX to PDF"""
        try:
            from docx2pdf import convert
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.pdf"
            output_path = OUTPUT_DIR / output_name
            convert(str(input_file), str(output_path))
            
            if output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": "Falha na conversão"}
        except ImportError:
            return {"success": False, "error": "docx2pdf não instalado: pip install docx2pdf"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_xlsx_to_csv(input_path: str) -> Dict[str, Any]:
        """Convert XLSX to CSV"""
        try:
            import openpyxl
            import csv
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.csv"
            output_path = OUTPUT_DIR / output_name
            
            wb = openpyxl.load_workbook(input_file, read_only=True, data_only=True)
            ws = wb.active
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for row in ws.iter_rows(values_only=True):
                    writer.writerow(row)
            wb.close()
            
            return {"success": True, "output_path": str(output_path), "output_name": output_name,
                    "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
        except ImportError:
            return {"success": False, "error": "openpyxl não instalado: pip install openpyxl"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_pptx_to_pdf(input_path: str) -> Dict[str, Any]:
        """Convert PPTX to PDF"""
        try:
            import comtypes.client
            input_file = Path(input_path).resolve()
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.pdf"
            output_path = (OUTPUT_DIR / output_name).resolve()
            
            ppt = comtypes.client.CreateObject("Powerpoint.Application")
            ppt.Visible = 1
            deck = ppt.Presentations.Open(str(input_file))
            deck.SaveAs(str(output_path), 32)
            deck.Close()
            ppt.Quit()
            
            if output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": "Falha na conversão"}
        except ImportError:
            return {"success": False, "error": "comtypes não instalado: pip install comtypes"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_txt_to_pdf(input_path: str) -> Dict[str, Any]:
        """Convert TXT to PDF"""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
            from reportlab.lib.units import inch
            
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.pdf"
            output_path = OUTPUT_DIR / output_name
            
            with open(input_file, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            
            c = canvas.Canvas(str(output_path), pagesize=letter)
            width, height = letter
            c.setFont("Helvetica", 10)
            y = height - inch
            
            for line in text.split('\n'):
                if y < inch:
                    c.showPage()
                    c.setFont("Helvetica", 10)
                    y = height - inch
                c.drawString(inch, y, line[:100])
                y -= 12
            c.save()
            
            return {"success": True, "output_path": str(output_path), "output_name": output_name,
                    "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
        except ImportError:
            return {"success": False, "error": "reportlab não instalado: pip install reportlab"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === PDF CONVERTERS ===
    @staticmethod
    def convert_pdf_to_images(input_path: str, fmt: str = "png", dpi: int = 200) -> Dict[str, Any]:
        """Convert PDF pages to images"""
        try:
            from pdf2image import convert_from_path
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_folder = OUTPUT_DIR / f"{input_file.stem}_{uuid.uuid4().hex[:8]}"
            output_folder.mkdir(exist_ok=True)
            
            poppler = None
            for p in [r"C:\poppler\bin", r"C:\Program Files\poppler\bin"]:
                if os.path.exists(p):
                    poppler = p
                    break
            
            images = convert_from_path(str(input_file), dpi=dpi, poppler_path=poppler)
            files = []
            for i, img in enumerate(images):
                name = f"page_{i+1}.{fmt}"
                path = output_folder / name
                img.save(path, fmt.upper())
                files.append({"name": name, "path": str(path)})
            
            return {"success": True, "output_folder": str(output_folder), "files": files,
                    "total_pages": len(files)}
        except ImportError:
            return {"success": False, "error": "pdf2image não instalado: pip install pdf2image"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def convert_pdf_to_docx(input_path: str) -> Dict[str, Any]:
        """Convert PDF to DOCX"""
        try:
            from pdf2docx import Converter
            input_file = Path(input_path)
            if not input_file.exists():
                return {"success": False, "error": "Arquivo não encontrado"}
            
            output_name = f"{input_file.stem}_{uuid.uuid4().hex[:8]}.docx"
            output_path = OUTPUT_DIR / output_name
            
            cv = Converter(str(input_file))
            cv.convert(str(output_path))
            cv.close()
            
            if output_path.exists():
                return {"success": True, "output_path": str(output_path), "output_name": output_name,
                        "size_formatted": UtilitiesService._format_size(output_path.stat().st_size)}
            return {"success": False, "error": "Falha na conversão"}
        except ImportError:
            return {"success": False, "error": "pdf2docx não instalado: pip install pdf2docx"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === VIDEO URL TO MP3 ===
    @staticmethod
    def convert_video_url_to_mp3(url: str, bitrate: str = "192") -> Dict[str, Any]:
        """Download video from URL and convert to MP3"""
        try:
            import yt_dlp
            output_template = str(OUTPUT_DIR / f"%(title).50s_{uuid.uuid4().hex[:8]}.%(ext)s")
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3',
                                    'preferredquality': bitrate}],
                'outtmpl': output_template,
                'noplaylist': True,
                'quiet': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'video')
            
            files = sorted(OUTPUT_DIR.glob("*.mp3"), key=lambda x: x.stat().st_mtime, reverse=True)
            if files:
                return {"success": True, "output_path": str(files[0]), "output_name": files[0].name,
                        "title": title, "size_formatted": UtilitiesService._format_size(files[0].stat().st_size)}
            return {"success": False, "error": "Arquivo não encontrado"}
        except ImportError:
            return {"success": False, "error": "yt-dlp não instalado: pip install yt-dlp"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === UTILITIES ===
    @staticmethod
    def get_output_dir() -> str:
        return str(OUTPUT_DIR)
    
    @staticmethod
    def list_converted_files() -> Dict[str, Any]:
        """List all converted files"""
        files = []
        for f in OUTPUT_DIR.iterdir():
            if f.is_file():
                files.append({"name": f.name, "path": str(f), "size": f.stat().st_size,
                              "size_formatted": UtilitiesService._format_size(f.stat().st_size),
                              "modified": f.stat().st_mtime})
        files.sort(key=lambda x: x["modified"], reverse=True)
        return {"success": True, "files": files[:50], "output_dir": str(OUTPUT_DIR)}
    
    @staticmethod
    def clear_converted_files() -> Dict[str, Any]:
        """Clear all converted files"""
        try:
            count = 0
            for f in OUTPUT_DIR.iterdir():
                if f.is_file():
                    f.unlink()
                    count += 1
                elif f.is_dir():
                    shutil.rmtree(f)
                    count += 1
            return {"success": True, "deleted": count}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def check_dependencies() -> Dict[str, Any]:
        """Check which dependencies are available"""
        deps = {}
        deps["ffmpeg"] = get_ffmpeg_path() is not None
        
        try:
            from PIL import Image
            deps["pillow"] = True
        except ImportError:
            deps["pillow"] = False
        
        try:
            import cairosvg
            deps["cairosvg"] = True
        except ImportError:
            deps["cairosvg"] = False
        
        try:
            from docx2pdf import convert
            deps["docx2pdf"] = True
        except ImportError:
            deps["docx2pdf"] = False
        
        try:
            import openpyxl
            deps["openpyxl"] = True
        except ImportError:
            deps["openpyxl"] = False
        
        try:
            from reportlab.pdfgen import canvas
            deps["reportlab"] = True
        except ImportError:
            deps["reportlab"] = False
        
        try:
            from pdf2image import convert_from_path
            deps["pdf2image"] = True
        except ImportError:
            deps["pdf2image"] = False
        
        try:
            from pdf2docx import Converter
            deps["pdf2docx"] = True
        except ImportError:
            deps["pdf2docx"] = False
        
        try:
            import yt_dlp
            deps["yt_dlp"] = True
        except ImportError:
            deps["yt_dlp"] = False
        
        return {"success": True, "dependencies": deps}
