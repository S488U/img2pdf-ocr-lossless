import img2pdf
import os
from PIL import Image

# ================= CONFIGURATION =================
INPUT_DIR = "./input"   # <--- UPDATE THIS
OUTPUT_DIR = "./output" # <--- UPDATE THIS
# =================================================

def convert_images():
    if not os.path.isdir(INPUT_DIR):
        print(f"Error: Input directory '{INPUT_DIR}' does not exist.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Get all jpg/jpeg files
    files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(('.jpg', '.jpeg'))]
    files.sort() # Sort alphabetically

    if not files:
        print("No JPG files found.")
        return

    print(f"Found {len(files)} images. Processing...")

    for filename in files:
        file_path = os.path.join(INPUT_DIR, filename)
        
        # Output: "Image Name.jpg" -> "Image Name.pdf"
        name_without_ext = os.path.splitext(filename)[0]
        output_pdf_path = os.path.join(OUTPUT_DIR, f"{name_without_ext}.pdf")

        try:
            rotation_arg = None
            
            # 1. Open image to check dimensions (Portrait vs Landscape)
            with Image.open(file_path) as img:
                width, height = img.size
                
                if height > width:
                    # Image is Portrait. We need to rotate it 90 deg to make it Landscape.
                    # We check if the modern Enum exists, otherwise fallback to integer.
                    try:
                        rotation_arg = img2pdf.Rotation.e90
                    except AttributeError:
                        rotation_arg = 90  # Fallback for older/different versions

            # 2. Convert to PDF
            # We pass 'rotation' directly to convert(), NOT to layout_fun
            with open(output_pdf_path, "wb") as f:
                if rotation_arg:
                    f.write(img2pdf.convert(file_path, rotation=rotation_arg))
                else:
                    f.write(img2pdf.convert(file_path))
            
            print(f"[Done] {filename} -> {os.path.basename(output_pdf_path)}")

        except Exception as e:
            print(f"[Error] Failed to convert {filename}: {e}")

if __name__ == "__main__":
    convert_images()
