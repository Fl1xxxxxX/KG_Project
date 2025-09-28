class ImageProcessor {
    constructor() {
        this.initializeEventListeners();
        this.processing = false;
        this.selectedFiles = [];
    }

    initializeEventListeners() {
        // Слайдер качества
        const qualityInput = document.getElementById('qualityInput');
        const qualityValue = document.getElementById('qualityValue');
        
        qualityInput.addEventListener('input', () => {
            qualityValue.textContent = qualityInput.value;
        });

        // Выбор файлов
        const folderInput = document.getElementById('folderInput');
        const fileCount = document.getElementById('fileCount');
        
        folderInput.addEventListener('change', (e) => {
            const files = e.target.files;
            this.selectedFiles = Array.from(files).filter(file => 
                file.type.startsWith('image/') || file.name.toLowerCase().endsWith('.cr2')
            );
            fileCount.textContent = `Selected files: ${this.selectedFiles.length}`;
            
            if (this.selectedFiles.length === 0) {
                fileCount.textContent += ' (images only)';
            }
        });

        // Форма обработки
        const form = document.getElementById('uploadForm');
        form.addEventListener('submit', (e) => this.handleSubmit(e));
    }

    async handleSubmit(e) {
        e.preventDefault();
        
        if (this.processing) return;
        
        if (this.selectedFiles.length === 0) {
            this.showError('Please select folder with images (PNG, JPG, WebP, CR2, etc.)');
            return;
        }

        this.processing = true;
        this.showLoading(this.selectedFiles.length);
        this.hideResults();
        this.hideError();

        const formData = new FormData();
        this.selectedFiles.forEach(file => {
            formData.append('folder', file);
        });

        formData.append('algorithm', document.getElementById('algorithmSelect').value);
        formData.append('quality', document.getElementById('qualityInput').value);
        formData.append('zone_width', document.getElementById('zoneWidth').value);
        formData.append('zone_height', document.getElementById('zoneHeight').value);

        const startTime = Date.now();

        try {
            const response = await this.sendRequest('/process', formData);
            
            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                const text = await response.text();
                throw new Error(`Server returned non-JSON: ${text.substring(0, 100)}...`);
            }
            
            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || `HTTP error ${response.status}`);
            }

            if (result.error) {
                throw new Error(result.error);
            }

            const processingTime = ((Date.now() - startTime) / 1000).toFixed(2);
            this.showResults(result, this.selectedFiles.length, processingTime);

        } catch (error) {
            console.error('Error:', error);
            this.showError(error.message || 'Processing error occurred');
        } finally {
            this.processing = false;
            this.hideLoading();
        }
    }

    async sendRequest(url, formData) {
        return fetch(url, {
            method: 'POST',
            body: formData,
            headers: {
                'Accept': 'application/json'
            }
        });
    }

    showLoading(totalFiles) {
        const loading = document.getElementById('loading');
        const progressBar = document.getElementById('progressBar');
        
        loading.style.display = 'block';
        document.getElementById('uploadForm').style.opacity = '0.5';
        progressBar.style.width = '0%';
        
        // Симуляция прогресса
        let progress = 0;
        const interval = setInterval(() => {
            progress += 2;
            if (progress <= 90) {
                this.updateProgress(progress);
            }
        }, 300);
        
        this.progressInterval = interval;
    }

    hideLoading() {
        const loading = document.getElementById('loading');
        loading.style.display = 'none';
        document.getElementById('uploadForm').style.opacity = '1';
        
        if (this.progressInterval) {
            clearInterval(this.progressInterval);
        }
        
        this.updateProgress(0);
    }

    showResults(result, fileCount, processingTime) {
        const results = document.getElementById('results');
        const downloadLink = document.getElementById('downloadLink');
        const viewPdfLink = document.getElementById('viewPdfLink');
        const processedCount = document.getElementById('processedCount');
        const processingTimeEl = document.getElementById('processingTime');

        processedCount.textContent = result.processed_count || fileCount;
        processingTimeEl.textContent = processingTime;
        
        // Используем только имя файла для безопасности
        const pdfFilename = result.pdf_filename || 'report.pdf';
        downloadLink.href = `/download?filename=${encodeURIComponent(pdfFilename)}`;
        viewPdfLink.href = `/view_pdf?filename=${encodeURIComponent(pdfFilename)}`;

        results.style.display = 'block';
        this.updateProgress(100);
    }

    hideResults() {
        document.getElementById('results').style.display = 'none';
    }

    showError(message) {
        const error = document.getElementById('error');
        const errorMessage = document.getElementById('errorMessage');
        
        errorMessage.textContent = message;
        error.style.display = 'block';
        
        // Автоматическое скрытие через 10 секунд
        setTimeout(() => {
            this.hideError();
        }, 10000);
    }

    hideError() {
        document.getElementById('error').style.display = 'none';
    }

    updateProgress(progress) {
        const progressBar = document.getElementById('progressBar');
        progressBar.style.width = `${progress}%`;
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    new ImageProcessor();
});

// Глобальная обработка ошибок
window.addEventListener('error', (e) => {
    console.error('Global error:', e.error);
});

window.addEventListener('unhandledrejection', (e) => {
    console.error('Unhandled promise rejection:', e.reason);
    e.preventDefault();
});