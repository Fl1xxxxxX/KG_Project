from flask import Flask, render_template, request, send_file, jsonify
import os
import time
import traceback
from utils import allowed_file, transliterate_filename, cleanup_directories
from compress_utils import compress_image, calculate_distortion, analyze_zones
from report_utils import create_pdf_report

app = Flask(__name__)

app.config['UPLOAD_FOLDER'] = './uploads'
app.config['PROCESSED_FOLDER'] = './processed'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_images():
    """Обработка изображения и генерация PDF"""
    try:
        if not cleanup_directories(app.config['UPLOAD_FOLDER'], app.config['PROCESSED_FOLDER']):
            return jsonify({'error': 'Failed to cleanup directories'}), 500
        
        if 'folder' not in request.files:
            return jsonify({'error': 'No folder selected'}), 400
        
        files = request.files.getlist('folder')
        if not files or files[0].filename == '':
            return jsonify({'error': 'No files selected'}), 400
        
        algorithm = request.form.get('algorithm', 'jpeg')
        quality = int(request.form.get('quality', 80))
        zone_width = int(request.form.get('zone_width', 100))
        zone_height = int(request.form.get('zone_height', 100))
        
        if quality < 1 or quality > 100:
            return jsonify({'error': 'Quality must be between 1 and 100'}), 400
        
        if zone_width < 10 or zone_height < 10:
            return jsonify({'error': 'Zone size must be at least 10px'}), 400
        
        results = []
        processed_files = 0
        
        for file in files:
            filename = transliterate_filename(file.filename)
            if file.filename == '' or not allowed_file(file.filename):
                continue
            
            original_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            try:
                file.save(original_path)
                
                if not os.path.exists(original_path):
                    print(f"File not saved: {original_path}")
                    continue
                    
                processed_files += 1
                
                processed_filename = f"compressed_{int(time.time())}_{filename}"
                processed_path = os.path.join(app.config['PROCESSED_FOLDER'], processed_filename)
                
                processed_path = compress_image(original_path, algorithm, quality, processed_path)
                
                if not os.path.exists(processed_path):
                    print(f"Compressed file not created: {processed_path}")
                    continue
                
                overall_distortion, orig_img, comp_img = calculate_distortion(original_path, processed_path)
                zones = analyze_zones(orig_img, comp_img, zone_width, zone_height)
                
                results.append({
                    'filename': filename,
                    'original_path': original_path,
                    'processed_path': processed_path,
                    'overall_distortion': overall_distortion,
                    'zones': zones,
                    'original_width': orig_img.shape[1],
                    'original_height': orig_img.shape[0]
                })
                
            except Exception as e:
                print(f"Error processing file {filename}: {str(e)}")
                continue
        
        if not results:
            return jsonify({'error': 'No images processed successfully. Check file formats.'}), 400
        
        from werkzeug.utils import secure_filename
        pdf_filename = f'report_{int(time.time())}.pdf'
        pdf_path = os.path.join(app.config['PROCESSED_FOLDER'], secure_filename(pdf_filename))
        create_pdf_report(results, pdf_path)
        
        return jsonify({
            'success': True,
            'pdf_path': pdf_path,
            'pdf_filename': pdf_filename,
            'processed_count': len(results),
            'total_files': processed_files
        })
        
    except Exception as e:
        print(f"Error processing images: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'Processing error: {str(e)}'}), 500

@app.route('/view_pdf')
def view_pdf():
    """Просмотр PDF в браузере"""
    try:
        pdf_filename = request.args.get('filename')
        if not pdf_filename:
            return jsonify({'error': 'No path specified'}), 400
        
        pdf_path = os.path.join(app.config['PROCESSED_FOLDER'], pdf_filename)
        
        if not os.path.exists(pdf_path):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(
            pdf_path,
            as_attachment=False,
            mimetype='application/pdf'
        )
        
    except Exception as e:
        print(f"PDF view error: {str(e)}")
        return jsonify({'error': f'PDF view error: {str(e)}'}), 500

@app.route('/download')
def download_pdf():
    """Скачивание PDF"""
    try:
        pdf_filename = request.args.get('filename')
        if not pdf_filename:
            return jsonify({'error': 'No path specified'}), 400
        
        pdf_path = os.path.join(app.config['PROCESSED_FOLDER'], pdf_filename)
        
        if not os.path.exists(pdf_path):
            return jsonify({'error': 'File not found'}), 404

        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=os.path.basename(pdf_path)
        )
        
    except Exception as e:
        print(f"Download error: {str(e)}")
        return jsonify({'error': f'Download error: {str(e)}'}), 500

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File size too large'}), 413

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    print("Starting server...")
    app.run(debug=False, host='0.0.0.0', port=5000)