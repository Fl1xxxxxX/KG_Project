import os
import tempfile
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_pdf_report(images_data, processed_path):
    """
    Генерация PDF отчета
    
    Функция принимает словарь с данными о изображении и генерирует
    PDF документ с выводом данных
    
    Args:
        images_data (dict): данные о каждом изображении
        processed_path (str): путь для сохранения отчета
    
    Returns: None
    
    Raises:
        PDF creation error:
    """
    try:
        c = canvas.Canvas(processed_path, pagesize=letter)
        page_width, page_height = letter
        
        for img_data in images_data:
            try:
                if not os.path.exists(img_data['processed_path']):
                    continue
                    
                img = Image.open(img_data['processed_path'])
                suffix = '.' + str(img.format).lower()
                
                original_width, original_height = img.size
                max_width, max_height = 400, 300
                
                ratio = min(max_width / original_width, max_height / original_height)
                new_width = int(original_width * ratio)
                new_height = int(original_height * ratio)
                
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                fd, temp_img_path = tempfile.mkstemp(suffix=suffix)
                os.close(fd)
                img.save(temp_img_path)
                
                x_pos = (page_width - new_width) / 2
                y_pos = page_height - new_height - 100
                
                c.drawImage(temp_img_path, x_pos, y_pos, width=new_width, height=new_height)
                
                text_y_position = y_pos - 20

                if img_data['zones']:
                    max_zone = max(img_data['zones'], key=lambda x: x['distortion'])

                if max_zone['distortion'] == 0:
                    c.setFont("Helvetica-Bold", 14)
                    c.drawString(50, text_y_position, "THIS FILE WAS NOT COMPRESSED")
                    text_y_position -= 20

                    c.drawString(50, text_y_position, f"File: {img_data['filename']}")
                    text_y_position -= 20

                else:
                    c.setFont("Helvetica-Bold", 14)
                    c.drawString(50, text_y_position, f"File: {os.path.basename(img_data['processed_path'])}")
                    text_y_position -= 20

                    c.drawString(50, text_y_position, f"Source file name: {img_data['filename']}")
                    text_y_position -= 20
                
                c.setFont("Helvetica", 12)
                c.drawString(50, text_y_position, f"Overall Distortion: {img_data['overall_distortion']:.2f}%")
                text_y_position -= 20
                
                c.drawString(50, text_y_position, f"Original Size: {original_width}x{original_height}")
                text_y_position -= 20
                
                c.drawString(50, text_y_position, f"Size in PDF: {new_width}x{new_height}")
                text_y_position -= 20
                
                if max_zone['distortion'] != 0:
                    scale_x = new_width / img_data['original_width']
                    scale_y = new_height / img_data['original_height']
                    
                    c.setStrokeColorRGB(0.2, 1, 0)
                    c.setLineWidth(2)
                    c.rect(x_pos + max_zone['x'] * scale_x, 
                        y_pos + (img_data['original_height'] - max_zone['y'] - max_zone['height']) * scale_y,
                        max_zone['width'] * scale_x, 
                        max_zone['height'] * scale_y)
                    
                c.setFillColorRGB(1, 0, 0)
                c.drawString(50, text_y_position, f"Max Distortion Zone(coordinates of the upper left corner): ({"None" if max_zone['distortion'] == 0 else str(max_zone['x']) + "," + str(max_zone['y'])})")
                text_y_position -= 20
                
                c.drawString(50, text_y_position, f"Distortion Level: {max_zone['distortion']:.2f}%")
                text_y_position -= 20
                c.setFillColorRGB(0, 0, 0)
                
                c.showPage()
                
                if os.path.exists(temp_img_path):
                    os.remove(temp_img_path)
                    
            except Exception as e:
                print(f"Error adding image to PDF: {str(e)}")
                continue
        
        c.save()
    except Exception as e:
        raise Exception(f"PDF creation error: {str(e)}")