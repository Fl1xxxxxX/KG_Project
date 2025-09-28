import os
import cv2
import numpy as np
from PIL import Image
import shutil

def compress_image(image_path, algorithm, quality, processed_path):
    """
    Сжатие изображения выбранным методом jpeg/webp в выбранном качестве 0-100

    В случае, когда сжатое изображение весит больше исходного, копирует исходное изображение
    
    Args:
        image_path (str): путь к изображению для сжатия
        algorithm (str): выбранный алгоритм сжатия
        quality (int): качество сжатия
        processed_path (str): путь для сохранения сжатого изображения
    
    Returns:
        str: путь к обработанному изображению(нужно, так как может меняться расширение файла)
    
    Raises:
        Source file does not exist:
        Compressed file not created:
        Image compression error:
    """
    try:
        if not os.path.exists(image_path):
            raise Exception(f"Source file does not exist: {image_path}")
            
        img = Image.open(image_path)
        original_size = os.path.getsize(image_path)
        
        if algorithm == 'jpeg':
            if img.mode != 'RGB':
                img = img.convert('RGB')
            processed_path = os.path.splitext(processed_path)[0] + '.jpg'
            img.save(processed_path, 'JPEG', quality=quality, optimize=True)
        elif algorithm == 'webp':
            processed_path = os.path.splitext(processed_path)[0] + '.webp'
            img.save(processed_path, 'WEBP', quality=quality, method=6)

        if not os.path.exists(processed_path):
            raise Exception(f"Compressed file not created: {processed_path}")
        compressed_size = os.path.getsize(processed_path)

        if compressed_size >= original_size:
            shutil.copy2(image_path, processed_path)
        
        return processed_path
        
    except Exception as e:
        raise Exception(f"Image compression error: {str(e)}")

def calculate_distortion(original_path, processed_path):
    """
    Вычисление процента искажения сжатого изображения
    
    Args:
        original_path (str): путь к оригинальному изображению
        processed_path (str): путь к сжатому изображению
    
    Returns:
        int: значение искажения в процентах
        numpy.ndarray: матричное представление оргинального изображения
        numpy.ndarray: матричное представление сжатого изображения
    
    Raises:
        Original file does not exist:
        Compressed file does not exist:
        Failed to load original image:
        Failed to load compressed image:
        Distortion calculation error:
    """
    try:
        if not os.path.exists(original_path):
            raise Exception(f"Original file does not exist: {original_path}")
        if not os.path.exists(processed_path):
            raise Exception(f"Compressed file does not exist: {processed_path}")

        try:
            orig_pil = Image.open(original_path)
            orig = np.array(orig_pil)
            if len(orig.shape) == 3 and orig.shape[2] == 4:
                orig = orig[:, :, :3]
            orig = cv2.cvtColor(orig, cv2.COLOR_RGB2BGR)
        except Exception as pil_error:
            raise Exception(f"Failed to load original image: {original_path}. Error: {str(pil_error)}")
        
        try:
            comp_pil = Image.open(processed_path)
            comp = np.array(comp_pil)
            if len(comp.shape) == 3 and comp.shape[2] == 4:
                comp = comp[:, :, :3]
            comp = cv2.cvtColor(comp, cv2.COLOR_RGB2BGR)
        except Exception as pil_error:
            raise Exception(f"Failed to load compressed image: {processed_path}. Error: {str(pil_error)}")
        
        if orig.shape != comp.shape:
            comp = cv2.resize(comp, (orig.shape[1], orig.shape[0]))
        
        orig_float = orig.astype(np.float32)
        comp_float = comp.astype(np.float32)
        
        mse = np.mean((orig_float - comp_float) ** 2)
        
        if mse == 0:
            return 0.0, np.zeros_like(orig), np.zeros_like(comp)
        
        max_pixel = 255.0
        psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
        
        distortion_percent = max(0, min(100, (50 - psnr) * 2))
        
        return distortion_percent, orig, comp
        
    except Exception as e:
        raise Exception(f"Distortion calculation error: {str(e)}")

def analyze_zones(original, compressed, zone_width, zone_height):
    """
    Вычисление процента искажений отдельных зон(с заданным размером) изображения
    
    Args:
        original (numpy.ndarray): матричное представление оргинального изображения
        compressed (numpy.ndarray): матричное представление сжатого изображения
        zone_width (int): ширина зон
        zone_height (int): высота зон
    
    Returns:
        list[dict]: возвращает список словарей с данными о каждой зоне изображения
    
    Raises:
        Zone analysis error:
    """
    try:
        h, w = original.shape[:2]
        zones = []
        
        zone_width = min(zone_width, w)
        zone_height = min(zone_height, h)
        
        for y in range(0, h, zone_height):
            for x in range(0, w, zone_width):
                end_x = min(x + zone_width, w)
                end_y = min(y + zone_height, h)
                
                zone_orig = original[y:end_y, x:end_x]
                zone_comp = compressed[y:end_y, x:end_x]
                
                if zone_orig.size > 0 and zone_comp.size > 0:
                    diff = cv2.absdiff(zone_orig, zone_comp)
                    mse = np.mean(diff.astype(np.float32) ** 2)
                    
                    if mse == 0:
                        distortion = 0
                    else:
                        psnr = 20 * np.log10(255.0 / np.sqrt(mse))
                        distortion = max(0, min(100, (50 - psnr) * 2))
                    
                    zones.append({
                        'x': x, 'y': y,
                        'width': end_x - x,
                        'height': end_y - y,
                        'distortion': distortion
                    })

        return zones
    except Exception as e:
        raise Exception(f"Zone analysis error: {str(e)}")