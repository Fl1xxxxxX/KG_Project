import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.gif', '.cr2'}

def allowed_file(filename):
    """Проверка файла на соответствие доступным форматам(проверка расширения)"""
    return '.' in filename and os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS

def transliterate_filename(filename):
    """
    Транслитерация имени файла
    
    Заменяет символы кириллицы на соответствующие им транслитные символы латиницы, 
    делает имя файла безопасным
    
    Args:
        filename (str): имя файла для транлитерации
    
    Returns:
        str: транслитное имя файла
    """
    translit_map = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
        'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
        'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
        'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '',
        'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya'
    }
    
    name, ext = os.path.splitext(filename)
    name = os.path.basename(name)

    transliterated = ''.join(translit_map.get(c.lower(), c) for c in name) 
    
    return secure_filename(transliterated + ext)

def cleanup_directories(upload_folder, processed_folder):
    """
    Очищает папки uploads(загрузочная) и processed(обработанные изображения + pdf)
    
    Args:
        upload_folder (str): путь к загрузочной директории
        processed_folder (str): путь к директории с обработанными изображениями
    
    Returns:
        bool: возвращает True в случае, если не произошло ошибок удаления файла, в противном случае возвращает False
    """
    try:
        for folder in [upload_folder, processed_folder]:
            for filename in os.listdir(folder):
                file_path = os.path.join(folder, filename)
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Error deleting file {file_path}: {str(e)}")
        return True
    except Exception as e:
        print(f"Cleanup error: {str(e)}")
        return False