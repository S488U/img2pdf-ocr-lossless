import img2pdf
import os
import sys
import shutil
import subprocess
from PIL import Image, ImageEnhance
from pypdf import PdfWriter, PdfReader, Transformation

# ================= CONFIGURATION =================
INPUT_DIR = "./input"
OUTPUT_DIR = "./output"
# 3 is the sweet spot for finding small text like "ID"
UPSCALE_FACTOR = 3  
# =================================================

def check_dependencies():
    if not shutil.which("tesseract"):
        print("Error: 'tesseract' is not installed. Run: sudo pacman -S tesseract")
        sys.exit(1)

def create_high_contrast_image(input_path, output_path):
    """
    Creates a temporary image optimized for OCR:
    1. Upscaled (for small text).
    2. Binarized (Black text on White) to fix 'l' vs 'I'.
    """
    with Image.open(input_path) as img:
        img = img.convert('L') # Convert to Greyscale

        # 1. Resize (Lanczos for sharpness)
        new_size = (img.width * UPSCALE_FACTOR, img.height * UPSCALE_FACTOR)
        img = img.resize(new_size, Image.Resampling.LANCZOS)

        # 2. Increase Contrast drastically
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)

        # 3. Threshold (Make it strictly Black and White)
        img = img.point(lambda x: 0 if x < 140 else 255, '1')
        
        img.save(output_path, dpi=(300, 300))
        return new_size

def generate_text_only_pdf(image_path, output_pdf_path):
    """
    Runs Tesseract to create a PDF containing ONLY invisible text.
    Returns True if successful, False otherwise.
    """
    cmd = [
        "tesseract",
        image_path,
        os.path.splitext(output_pdf_path)[0], # tesseract adds extension automatically
        "-l", "eng",
        "-c", "textonly_pdf=1",
        "pdf"
    ]
    
    # Capture output so we can see errors if it fails
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"      [Tesseract Error] {result.stderr.strip()}")
        return False
    return True

def process_images():
    check_dependencies()
    if not os.path.isdir(INPUT_DIR):
        print(f"Error: Directory {INPUT_DIR} not found.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # --- UPDATED TO SUPPORT PNG AND TIFF ---
    supported_extensions = ('.jpg', '.jpeg', '.png', '.tif', '.tiff')
    files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(supported_extensions)]

    if not files:
        print("No compatible images (JPG, PNG, TIFF) found.")
        return

    print(f"Processing {len(files)} images (Method: Color Preserve + OCR)...")

    for filename in files:
        input_path = os.path.join(INPUT_DIR, filename)
        name_no_ext = os.path.splitext(filename)[0]
        final_output = os.path.join(OUTPUT_DIR, f"{name_no_ext}.pdf")
        
        # Temp names
        temp_visual_pdf = os.path.join(OUTPUT_DIR, f"temp_visual_{name_no_ext}.pdf")
        temp_ocr_img = os.path.join(OUTPUT_DIR, f"temp_ocr_{name_no_ext}.png")
        temp_text_pdf = os.path.join(OUTPUT_DIR, f"temp_text_{name_no_ext}.pdf") 

        try:
            print(f"Converting: {filename} ...")

            # 1. Create Visual Layer (Supports PNG/TIFF natively)
            with open(temp_visual_pdf, "wb") as f:
                with Image.open(input_path) as i:
                    rot = 90 if i.height > i.width else 0
                
                if rot == 90:
                    try:
                        f.write(img2pdf.convert(input_path, rotation=img2pdf.Rotation.e90))
                    except AttributeError:
                        f.write(img2pdf.convert(input_path, rotation=90))
                else:
                    f.write(img2pdf.convert(input_path))

            # 2. Create OCR Layer
            create_high_contrast_image(input_path, temp_ocr_img)
            
            # 3. Generate Transparent Text PDF
            success = generate_text_only_pdf(temp_ocr_img, temp_text_pdf)
            
            if not success:
                raise Exception("Tesseract failed to generate text PDF.")

            # 4. Merge Layers
            visual_reader = PdfReader(temp_visual_pdf)
            if not os.path.exists(temp_text_pdf):
                raise Exception("Text PDF file was not created by Tesseract.")
                
            text_reader = PdfReader(temp_text_pdf)
            writer = PdfWriter()

            visual_page = visual_reader.pages[0]
            text_page = text_reader.pages[0]

            scale_x = visual_page.mediabox.width / text_page.mediabox.width
            scale_y = visual_page.mediabox.height / text_page.mediabox.height

            op = Transformation().scale(sx=scale_x, sy=scale_y)
            text_page.add_transformation(op)
            
            visual_page.merge_page(text_page)
            writer.add_page(visual_page)

            with open(final_output, "wb") as f:
                writer.write(f)

            print(f"   [Done] Created {final_output}")

        except Exception as e:
            print(f"   [Error] Failed: {e}")
        
        finally:
            for p in [temp_visual_pdf, temp_ocr_img, temp_text_pdf]:
                if os.path.exists(p):
                    os.remove(p)

if __name__ == "__main__":
    process_images()
