from flask import Flask, render_template, request, send_file
from PIL import Image, ImageFilter, ImageEnhance
import os
import numpy as np

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'static'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def simple_background_removal(img, threshold=30):
    """
    Simple background removal using corner pixel as background color
    """
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    # Convert to numpy array
    data = np.array(img)
    
    # Get corner pixels to estimate background color
    h, w = data.shape[:2]
    corners = [
        data[0, 0],           # top-left
        data[0, w-1],         # top-right
        data[h-1, 0],         # bottom-left
        data[h-1, w-1]        # bottom-right
    ]
    
    # Use most common corner color as background
    from collections import Counter
    corner_colors = [tuple(corner[:3]) for corner in corners]
    bg_color = Counter(corner_colors).most_common(1)[0][0]
    
    # Create mask for pixels similar to background
    rgb_data = data[:, :, :3]
    diff = np.abs(rgb_data - bg_color).sum(axis=2)
    mask = diff < threshold
    
    # Set alpha to 0 for background pixels
    data[:, :, 3] = np.where(mask, 0, data[:, :, 3])
    
    return Image.fromarray(data, 'RGBA')

def cartoon_pixelate(image_path, output_path_display, output_path_download, pixel_size=9, colors=32, saturation=1.5, contrast=1.2, remove_bg=False):
    """
    Enhanced pixel art generator with cartoon effects - Selectable pixel size
    Creates two versions: enlarged for display and original pixel size for download
    """
    img = Image.open(image_path)
    
    # Remove background if requested
    if remove_bg:
        # Use simple background removal
        img = simple_background_removal(img, threshold=50)
        
        # Ensure RGBA mode for transparency
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
    else:
        # Convert to RGB if necessary (for non-transparent version)
        if img.mode != 'RGB':
            img = img.convert('RGB')
    
    # Enhance saturation for more cartoon-like colors
    if img.mode == 'RGBA':
        # For RGBA images, we need to handle alpha channel separately
        rgb_img = Image.new('RGB', img.size, (255, 255, 255))
        rgb_img.paste(img, mask=img.split()[-1])  # Use alpha as mask
        enhancer = ImageEnhance.Color(rgb_img)
        rgb_enhanced = enhancer.enhance(saturation)
        
        # Apply contrast
        enhancer = ImageEnhance.Contrast(rgb_enhanced)
        rgb_enhanced = enhancer.enhance(contrast)
        
        # Combine back with alpha
        alpha = img.split()[-1]
        img = rgb_enhanced.convert('RGBA')
        img.putalpha(alpha)
    else:
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(saturation)
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(contrast)
    
    # Apply slight blur to smooth edges before pixelation
    if img.mode == 'RGBA':
        # For RGBA, blur RGB channels and keep alpha separate
        alpha = img.split()[-1]
        rgb_img = img.convert('RGB')
        rgb_img = rgb_img.filter(ImageFilter.GaussianBlur(radius=0.5))
        img = rgb_img.convert('RGBA')
        img.putalpha(alpha)
    else:
        img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    
    # Color quantization (reduce color palette for cartoon effect)
    if img.mode == 'RGBA':
        # For RGBA images, quantize RGB and preserve alpha
        alpha = img.split()[-1]
        rgb_img = img.convert('RGB')
        rgb_img = rgb_img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
        rgb_img = rgb_img.convert('RGB')
        img = rgb_img.convert('RGBA')
        img.putalpha(alpha)
    else:
        img = img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
        img = img.convert('RGB')
    
    # Pixelation to specified size
    img_small = img.resize((pixel_size, pixel_size), resample=Image.NEAREST)
    
    # Save original pixel size version for download
    if img_small.mode == 'RGBA':
        img_small.save(output_path_download, 'PNG', optimize=True)
    else:
        img_small.save(output_path_download)
    
    # Create enlarged version for display (multiply by 10 for better visibility, max 512px)
    display_size = min(pixel_size * 10, 512)
    result_display = img_small.resize((display_size, display_size), Image.NEAREST)
    
    # Apply slight sharpening to enhance pixel edges for display version
    if result_display.mode == 'RGBA':
        # For RGBA, sharpen RGB channels and keep alpha separate
        alpha = result_display.split()[-1]
        rgb_img = result_display.convert('RGB')
        rgb_img = rgb_img.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=3))
        result_display = rgb_img.convert('RGBA')
        result_display.putalpha(alpha)
    else:
        result_display = result_display.filter(ImageFilter.UnsharpMask(radius=1, percent=150, threshold=3))
    
    # Save display version
    if result_display.mode == 'RGBA':
        result_display.save(output_path_display, 'PNG', optimize=True)
    else:
        result_display.save(output_path_display)
    
    return pixel_size, display_size

@app.route("/", methods=["GET", "POST"])
def index():
    error_message = None
    if request.method == "POST":
        file = request.files["image"]
        if file:
            # Check if file is PNG
            if not file.filename.lower().endswith('.png'):
                error_message = "กรุณาอัพโหลดไฟล์ PNG เท่านั้น!"
                return render_template("index.html", result_image=None, error=error_message)
            
            # Get parameters from form
            pixel_size = int(request.form.get("pixel_size", 9))
            colors = int(request.form.get("colors", 32))
            saturation = float(request.form.get("saturation", 1.5))
            contrast = float(request.form.get("contrast", 1.2))
            remove_bg = 'remove_bg' in request.form  # Check if checkbox is checked
            output_filename = request.form.get("output_filename", "pixel_art").strip()
            
            # Sanitize filename
            if not output_filename:
                output_filename = "pixel_art"
            
            # Remove invalid characters from filename
            import re
            output_filename = re.sub(r'[<>:"/\\|?*]', '', output_filename)
            
            input_path = os.path.join(UPLOAD_FOLDER, "input.png")
            output_path_display = os.path.join(OUTPUT_FOLDER, "output_display.png")
            output_path_download = os.path.join(OUTPUT_FOLDER, f"{output_filename}.png")
            file.save(input_path)
            
            try:
                actual_pixel_size, display_size = cartoon_pixelate(input_path, output_path_display, output_path_download,
                               pixel_size=pixel_size,
                               colors=colors,
                               saturation=saturation,
                               contrast=contrast,
                               remove_bg=remove_bg)
                
                return render_template("index.html", 
                                     result_image=output_path_display, 
                                     download_filename=f"{output_filename}.png",
                                     pixel_size=actual_pixel_size,
                                     display_size=display_size,
                                     error=None)
            except Exception as e:
                error_message = f"เกิดข้อผิดพลาด: {str(e)}"
                return render_template("index.html", result_image=None, error=error_message)
    
    return render_template("index.html", result_image=None, error=None)

@app.route("/download/<filename>")
def download_file(filename):
    """Download the 9x9 pixel art file"""
    try:
        file_path = os.path.join(OUTPUT_FOLDER, filename)
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, download_name=filename)
        else:
            return "ไฟล์ไม่พบ", 404
    except Exception as e:
        return f"เกิดข้อผิดพลาด: {str(e)}", 500

if __name__ == "__main__":
    app.run(debug=True)
