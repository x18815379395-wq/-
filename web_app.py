"""
租赁公司尽调报告自动生成系统 - Web应用版
主入口文件
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session, g
from werkzeug.utils import secure_filename
import tempfile
import uuid
from datetime import datetime
import time
import hashlib

import json
from src.data.data_processor import DataProcessor
from src.reports.report_generator import ReportGenerator
from src.utils.config_loader import ConfigLoader
from src.utils.pdf_parser import get_pdf_parser

# 全局报告状态字典，用于跟踪报告生成进度
report_status = {}

# 报告状态枚举
class ReportStatus:
    UPLOADING = 'uploading'
    PROCESSING = 'processing'
    GENERATING = 'generating'
    CONVERTING = 'converting'
    COMPLETED = 'completed'
    FAILED = 'failed'

# 配置允许上传的文件类型
ALLOWED_EXTENSIONS = {'pdf', 'xlsx', 'xls', 'md', 'markdown', 'json'}

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a random secret key in production
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max file size

# 用户和权限配置
# 生产环境中应使用数据库存储用户信息
USERS = {
    'admin': {
        'password_hash': hashlib.sha256('admin123'.encode()).hexdigest(),
        'role': 'admin',
        'permissions': ['upload', 'download', 'api_access', 'admin']
    },
    'user': {
        'password_hash': hashlib.sha256('user123'.encode()).hexdigest(),
        'role': 'user',
        'permissions': ['upload', 'download', 'api_access']
    },
    'guest': {
        'password_hash': hashlib.sha256('guest123'.encode()).hexdigest(),
        'role': 'guest',
        'permissions': ['upload']
    }
}

# 权限验证装饰器
def require_permission(permission):
    """
    权限验证装饰器
    :param permission: 需要的权限
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            
            user = USERS.get(session['user'])
            if not user or permission not in user['permissions']:
                return jsonify({'error': '没有权限访问该资源'}), 403
            
            return func(*args, **kwargs)
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator

def require_login(func):
    """
    登录验证装饰器
    """
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

# 全局配置对象
app_config = None

# 加载配置
def load_app_config():
    """在应用启动时加载配置"""
    global app_config
    app_config = ConfigLoader.load_config('config.yaml')

# 在应用启动时加载配置
with app.app_context():
    load_app_config()

# 获取所有可用模型
@app.route('/api/get_available_models', methods=['GET'])
@require_permission('api_access')
def get_available_models():
    """返回所有可用的模型配置"""
    try:
        # 从全局配置中获取LLM配置
        llm_config = app_config.get('llm', {})
        providers = llm_config.get('providers', {})
        
        # 构建可用模型列表（不包含敏感信息）
        available_models = []
        for provider_name, provider_config in providers.items():
            models = provider_config.get('models', [])
            provider_type = provider_config.get('type')
            
            for model_name in models:
                available_models.append({
                    'id': f"{provider_name}:{model_name}",
                    'name': model_name,
                    'provider': provider_name,
                    'type': provider_type,
                    'is_default': provider_name == llm_config.get('default_provider') and model_name == models[0]
                })
        
        return jsonify({
            'success': True,
            'models': available_models,
            'default_provider': llm_config.get('default_provider'),
            'fallback_order': llm_config.get('fallback_order', [])
        })
    except Exception as e:
        app.logger.error(f"获取可用模型失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# 设置模型偏好
@app.route('/api/set_model_preference', methods=['POST'])
def set_model_preference():
    """设置用户模型偏好"""
    try:
        data = request.json
        model_id = data.get('model_id')
        
        if not model_id:
            return jsonify({'success': False, 'error': '缺少模型ID'}), 400
        
        # 验证模型ID格式
        if ':' not in model_id:
            return jsonify({'success': False, 'error': '无效的模型ID格式'}), 400
        
        # 解析模型ID
        provider_name, model_name = model_id.split(':', 1)
        
        # 验证模型是否存在
        llm_config = app_config.get('llm', {})
        providers = llm_config.get('providers', {})
        
        if provider_name not in providers:
            return jsonify({'success': False, 'error': f'提供商 {provider_name} 不存在'}), 400
        
        if model_name not in providers[provider_name].get('models', []):
            return jsonify({'success': False, 'error': f'模型 {model_name} 不存在于提供商 {provider_name}'}), 400
        
        # 保存模型偏好到会话
        session['selected_model_id'] = model_id
        session['selected_provider'] = provider_name
        session['selected_model'] = model_name
        session['llm_config'] = {
            'default_provider': provider_name,
            'fallback_order': [provider_name],
            'providers': {
                provider_name: providers[provider_name]
            }
        }
        
        # 返回成功响应
        return jsonify({
            'success': True,
            'message': '模型偏好设置成功',
            'model_id': model_id,
            'provider': provider_name,
            'model': model_name
        })
    except Exception as e:
        app.logger.error(f"设置模型偏好失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# 测试模型连接性
@app.route('/api/test_model_connection', methods=['POST'])
def test_model_connection():
    """测试模型连接性"""
    try:
        data = request.json
        model_id = data.get('model_id')
        
        if not model_id:
            return jsonify({'success': False, 'error': '缺少模型ID'}), 400
        
        # 验证模型ID格式
        if ':' not in model_id:
            return jsonify({'success': False, 'error': '无效的模型ID格式'}), 400
        
        provider_name, model_name = model_id.split(':', 1)
        
        # 验证模型是否存在
        llm_config = app_config.get('llm', {})
        providers = llm_config.get('providers', {})
        
        if provider_name not in providers:
            return jsonify({'success': False, 'error': f'提供商 {provider_name} 不存在'}), 400
        
        if model_name not in providers[provider_name].get('models', []):
            return jsonify({'success': False, 'error': f'模型 {model_name} 不存在于提供商 {provider_name}'}), 400
        
        # 测试模型连接性
        from src.llm.client import LLMClient
        
        # 创建仅包含当前提供商的配置
        test_config = {
            'default_provider': provider_name,
            'fallback_order': [provider_name],
            'providers': {
                provider_name: providers[provider_name]
            }
        }
        
        llm_client = LLMClient(test_config)
        
        # 测试调用 - 使用简单的请求和较短的超时
        messages = [
            {"role": "system", "content": "你是一个AI助手，只需要简单回应'连接测试成功'"},
            {"role": "user", "content": "连接测试"}
        ]
        
        try:
            # 使用较短的超时和简单的请求
            response = llm_client.chat_complete(
                messages=messages,
                model=model_name,
                max_tokens=20,
                temperature=0.0
            )
            
            return jsonify({
                'success': True,
                'message': '模型连接成功',
                'model_id': model_id,
                'test_response': response.content.strip() if hasattr(response, 'content') else '连接成功'
            })
        except Exception as e:
            app.logger.error(f"模型连接测试失败: {e}")
            return jsonify({
                'success': False,
                'error': f'连接失败: {str(e)}',
                'model_id': model_id
            })
    except Exception as e:
        app.logger.error(f"测试模型连接失败: {e}")
        return jsonify({
            'success': False,
            'error': f'测试失败: {str(e)}',
            'model_id': data.get('model_id', '')
        }), 500

# 配置临时文件夹
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'temp_uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def allowed_file(filename):
    """检查文件扩展名是否被允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_unique_filename(original_filename):
    """为上传的文件生成唯一名称"""
    ext = original_filename.rsplit('.', 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    return unique_name


# 登录路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    登录路由
    """
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            return render_template('login.html', error='请输入用户名和密码')
        
        user = USERS.get(username)
        if not user:
            return render_template('login.html', error='用户名或密码错误')
        
        # 验证密码
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user['password_hash'] != password_hash:
            return render_template('login.html', error='用户名或密码错误')
        
        # 登录成功，保存用户信息到会话
        session['user'] = username
        session['role'] = user['role']
        session['permissions'] = user['permissions']
        
        return redirect(url_for('index'))
    
    return render_template('login.html')

# 注销路由
@app.route('/logout')
def logout():
    """
    注销路由
    """
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def index():
    """主页路由"""
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html')


@app.route('/api/get_report_status/<report_id>')
@require_login
@require_permission('download')
def get_report_status(report_id):
    """获取报告生成状态"""
    try:
        app.logger.info(f"用户 {session['user']} 请求获取报告状态，report_id: {report_id}")
        
        if report_id not in report_status:
            app.logger.warning(f"报告ID不存在: {report_id}")
            return jsonify({'success': False, 'error': '报告ID不存在'}), 404
        
        return jsonify({
            'success': True,
            'status': report_status[report_id]
        })
    except Exception as e:
        app.logger.error(f"获取报告状态时发生错误，report_id: {report_id}, 错误信息: {str(e)}")
        return jsonify({'success': False, 'error': '获取报告状态时发生错误'}), 500


@app.route('/upload', methods=['POST'])
def upload_files():
    """处理文件上传"""
    try:
        # 生成唯一报告ID
        report_id = str(uuid.uuid4())
        
        # 初始化报告状态
        report_status[report_id] = {
            'status': ReportStatus.UPLOADING,
            'message': '正在上传文件...',
            'progress': 0,
            'start_time': time.time()
        }
        
        # 获取上传的文件列表
        audit_reports = request.files.getlist('audit_reports')
        
        if not audit_reports or len(audit_reports) == 0:
            report_status[report_id]['status'] = ReportStatus.FAILED
            report_status[report_id]['message'] = '请上传文件'
            return jsonify({'error': '请上传文件'}), 400
        
        # 验证所有文件格式
        for report in audit_reports:
            if not allowed_file(report.filename):
                report_status[report_id]['status'] = ReportStatus.FAILED
                report_status[report_id]['message'] = '不支持的文件格式。支持的格式：PDF, Excel, Markdown, JSON'
                return jsonify({'error': '不支持的文件格式。支持的格式：PDF, Excel, Markdown, JSON'}), 400
        
        # 更新报告状态
        report_status[report_id]['status'] = ReportStatus.UPLOADING
        report_status[report_id]['message'] = '正在保存上传的文件...'
        report_status[report_id]['progress'] = 10
        
        # 保存上传的文件到临时位置
        audit_filepaths = []
        for report in audit_reports:
            audit_filename = get_unique_filename(report.filename)
            audit_filepath = os.path.join(app.config['UPLOAD_FOLDER'], audit_filename)
            report.save(audit_filepath)
            audit_filepaths.append(audit_filepath)
        
        # 更新报告状态
        report_status[report_id]['status'] = ReportStatus.PROCESSING
        report_status[report_id]['message'] = '正在处理数据...'
        report_status[report_id]['progress'] = 30
        
        # 创建一个临时配置用于当前会话
        # 加载主配置文件以获取LLM配置
        main_config = ConfigLoader.load_config('config.yaml')
        
        # 使用会话中保存的LLM配置（如果存在），否则使用主配置
        llm_config = session.get('llm_config', main_config.get('llm', {}))
        
        temp_config = {
            'data_sources': {
                'audit_reports': audit_filepaths,  # 使用列表存储多个文件路径
                'financial_statements': '',
                'business_info': '',
                'risk_indicators': ''
            },
            'report': {
                'template_path': 'templates/report_template.docx',
                'output_format': 'docx',
                'output_dir': 'output/',
                'title': '租赁公司尽职调查报告'
            },
            'analysis': {
                'financial_ratios': {
                    'debt_to_equity_threshold': 0.5,
                    'current_ratio_threshold': 1.0,
                    'roe_threshold': 0.1
                },
                'risk_assessment': {
                    'low_risk_threshold': 0.3,
                    'medium_risk_threshold': 0.7
                }
            },
            'company_fields': [
                'name', 'registered_capital', 'establishment_date', 'business_scope', 'shareholder_structure'
            ],
            'llm': llm_config
        }
        
        # 处理数据并生成报告
        processor = DataProcessor(temp_config)
        processed_data = processor.process_all_data()
        
        # 更新报告状态
        report_status[report_id]['status'] = ReportStatus.GENERATING
        report_status[report_id]['message'] = '正在生成Word报告...'
        report_status[report_id]['progress'] = 60
        
        generator = ReportGenerator(temp_config)
        
        # 创建输出目录
        os.makedirs(temp_config['report']['output_dir'], exist_ok=True)
        
        # 使用ReportGenerator生成详细报告
        generator = ReportGenerator(temp_config)
        
        # 生成详细报告
        generated_filepath = generator.generate_report(processed_data)
        
        # 获取实际生成的报告文件名
        report_filename = os.path.basename(generated_filepath)
        report_filepath = generated_filepath
        
        # 清理临时上传的文件
        try:
            for filepath in audit_filepaths:
                os.remove(filepath)
        except Exception as e:
            app.logger.error(f"清理临时文件失败: {e}")
        
        # 更新报告状态
        report_status[report_id]['status'] = ReportStatus.CONVERTING
        report_status[report_id]['message'] = '正在转换为PDF格式...'
        report_status[report_id]['progress'] = 80
        
        # 生成PDF报告
        pdf_filename = report_filename.replace('.docx', '.pdf')
        pdf_filepath = os.path.join(temp_config['report']['output_dir'], pdf_filename)
        
        # 转换为PDF - 使用新的PDFConverter类
        pdf_url = ''
        if generator.pdf_converter.convert_to_pdf(generated_filepath, pdf_filepath):
            # 验证生成的PDF文件
            if generator.pdf_converter._validate_pdf(pdf_filepath):
                pdf_url = url_for('download_report', filename=pdf_filename)
                app.logger.info(f"PDF报告已成功生成")
        else:
            app.logger.warning(f"转换为PDF失败，将返回Word文件")
        
        # 更新报告状态
        report_status[report_id]['status'] = ReportStatus.COMPLETED
        report_status[report_id]['message'] = '报告生成完成！'
        report_status[report_id]['progress'] = 100
        report_status[report_id]['end_time'] = time.time()
        report_status[report_id]['report_filename'] = report_filename
        report_status[report_id]['pdf_filename'] = pdf_filename
        report_status[report_id]['download_url'] = url_for('download_report', filename=report_filename)
        report_status[report_id]['pdf_url'] = pdf_url
        
        return jsonify({
            'success': True,
            'message': '报告生成成功！',
            'report_id': report_id,
            'download_url': url_for('download_report', filename=report_filename),
            'pdf_url': pdf_url,
            'report_filename': report_filename,
            'pdf_filename': pdf_filename,
            'has_pdf': bool(pdf_url),
            'pdf_conversion_status': 'success' if pdf_url else 'failed'
        })
        
    except Exception as e:
        app.logger.error(f"上传或处理文件时发生错误: {str(e)}")
        return jsonify({'error': f'处理文件时发生错误: {str(e)}'}), 500


@app.route('/download/<filename>')
def download_report(filename):
    """下载生成的报告"""
    try:
        from werkzeug.datastructures import FileStorage
        
        # 验证文件名安全性
        safe_filename = secure_filename(filename)
        filepath = os.path.join('output', safe_filename)
        
        # 检查文件是否存在
        if not os.path.exists(filepath):
            app.logger.error(f"报告文件不存在: {filepath}")
            return jsonify({'success': False, 'error': '报告文件不存在'}), 404
        
        # 检查文件是否为有效文件
        if not os.path.isfile(filepath):
            app.logger.error(f"路径不是有效文件: {filepath}")
            return jsonify({'success': False, 'error': '报告文件无效'}), 400
        
        # 检查文件大小，防止下载空文件
        if os.path.getsize(filepath) == 0:
            app.logger.error(f"报告文件大小为0: {filepath}")
            return jsonify({'success': False, 'error': '报告文件为空'}), 500
        
        # 记录下载日志
        app.logger.info(f"用户下载报告: {filename}")
        
        # 返回文件下载响应
        return send_file(
            filepath,
            as_attachment=True,
            download_name=safe_filename,
            mimetype='application/octet-stream'
        )
    except Exception as e:
        app.logger.error(f"下载报告时发生错误: {str(e)}")
        return jsonify({'success': False, 'error': f'下载失败: {str(e)}'}), 500


@app.route('/api/batch_download/<base_filename>')
def batch_download(base_filename):
    """批量下载Word和PDF报告"""
    try:
        import zipfile
        import tempfile
        
        # 构建文件名
        word_filename = base_filename
        pdf_filename = base_filename.replace('.docx', '.pdf')
        
        # 构建文件路径
        word_filepath = os.path.join('output', secure_filename(word_filename))
        pdf_filepath = os.path.join('output', secure_filename(pdf_filename))
        
        # 检查文件是否存在
        files_to_download = []
        if os.path.exists(word_filepath) and os.path.isfile(word_filepath) and os.path.getsize(word_filepath) > 0:
            files_to_download.append((word_filepath, word_filename))
        
        if os.path.exists(pdf_filepath) and os.path.isfile(pdf_filepath) and os.path.getsize(pdf_filepath) > 0:
            files_to_download.append((pdf_filepath, pdf_filename))
        
        if not files_to_download:
            return jsonify({'success': False, 'error': '没有可用的报告文件'}), 404
        
        # 创建临时ZIP文件
        with tempfile.NamedTemporaryFile(mode='w+b', suffix='.zip', delete=False) as temp_zip:
            temp_zip_path = temp_zip.name
            
            # 创建ZIP归档
            with zipfile.ZipFile(temp_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path, file_name in files_to_download:
                    zipf.write(file_path, file_name)
        
        # 记录下载日志
        app.logger.info(f"用户批量下载报告: {base_filename}")
        
        # 返回ZIP文件下载响应
        return send_file(
            temp_zip_path,
            as_attachment=True,
            download_name=f"报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
            mimetype='application/zip'
        )
    except Exception as e:
        app.logger.error(f"批量下载报告时发生错误: {str(e)}")
        return jsonify({'success': False, 'error': f'批量下载失败: {str(e)}'}), 500


# 添加定期清理过期报告文件和状态的功能
def cleanup_old_reports():
    """清理过期的报告文件和报告状态"""
    try:
        import time
        
        # 清理间隔（7天）
        cleanup_interval = 7 * 24 * 60 * 60
        current_time = time.time()
        
        # 清理过期的报告文件
        output_dir = 'output'
        if os.path.exists(output_dir):
            for filename in os.listdir(output_dir):
                filepath = os.path.join(output_dir, filename)
                if os.path.isfile(filepath):
                    # 检查文件修改时间
                    file_mtime = os.path.getmtime(filepath)
                    if current_time - file_mtime > cleanup_interval:
                        # 删除过期文件
                        os.remove(filepath)
                        app.logger.info(f"已清理过期报告文件: {filename}")
        
        # 清理过期的报告状态
        expired_report_ids = []
        for report_id, status_info in report_status.items():
            # 获取报告的开始时间或结束时间
            status_time = status_info.get('end_time', status_info.get('start_time', 0))
            if current_time - status_time > cleanup_interval:
                expired_report_ids.append(report_id)
        
        # 删除过期的报告状态
        for report_id in expired_report_ids:
            del report_status[report_id]
            app.logger.info(f"已清理过期报告状态: {report_id}")
            
    except Exception as e:
        app.logger.error(f"清理过期报告时发生错误: {str(e)}")


# 注册清理函数，在应用启动时运行一次
with app.app_context():
    cleanup_old_reports()


@app.route('/api/preview_report/<filename>')
def preview_report(filename):
    """预览报告，将Word报告转换为HTML格式"""
    try:
        from src.reports.report_generator import ReportFormatProcessor
        from src.utils.config_loader import ConfigLoader
        
        # 加载配置
        config = ConfigLoader.load_config('config.yaml')
        
        # 获取报告文件路径
        filepath = os.path.join('output', secure_filename(filename))
        if not os.path.exists(filepath):
            return jsonify({'success': False, 'error': '报告文件不存在'}), 404
        
        # 检查文件类型
        if filename.endswith('.pdf'):
            # 对于PDF文件，返回文件路径，前端使用PDF.js预览
            return jsonify({
                'success': True,
                'file_type': 'pdf',
                'file_path': url_for('download_report', filename=filename)
            })
        elif filename.endswith('.docx'):
            # 对于Word文件，转换为HTML
            format_processor = ReportFormatProcessor(config)
            html_content = format_processor.convert_doc_to_html(filepath)
            
            return jsonify({
                'success': True,
                'file_type': 'docx',
                'html_content': html_content
            })
        else:
            return jsonify({'success': False, 'error': '不支持的文件类型'}), 400
    except Exception as e:
        app.logger.error(f"预览报告时发生错误: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/process_data', methods=['POST'])
def process_data_api():
    """API端点：处理数据但不生成完整报告，只返回分析结果"""
    try:
        # 获取上传的文件列表
        audit_reports = request.files.getlist('audit_reports')
        
        if not audit_reports or len(audit_reports) == 0:
            return jsonify({'error': '请上传三年一期审计报告'}), 400
        
        # 保存上传的文件到临时位置
        audit_filepaths = []
        for report in audit_reports:
            audit_filename = get_unique_filename(report.filename)
            audit_filepath = os.path.join(app.config['UPLOAD_FOLDER'], audit_filename)
            report.save(audit_filepath)
            audit_filepaths.append(audit_filepath)
        
        # 创建临时配置
        # 加载主配置文件以获取LLM配置
        main_config = ConfigLoader.load_config('config.yaml')
        
        # 使用会话中保存的LLM配置（如果存在），否则使用主配置
        llm_config = session.get('llm_config', main_config.get('llm', {}))
        
        temp_config = {
            'data_sources': {
                'audit_reports': audit_filepaths,
                'financial_statements': '',
                'business_info': '',
                'risk_indicators': ''
            },
            'report': {
                'template_path': 'templates/report_template.docx',
                'output_format': 'docx',
                'output_dir': 'output/',
                'title': '租赁公司尽职调查报告'
            },
            'analysis': {
                'financial_ratios': {
                    'debt_to_equity_threshold': 0.5,
                    'current_ratio_threshold': 1.0,
                    'roe_threshold': 0.1
                },
                'risk_assessment': {
                    'low_risk_threshold': 0.3,
                    'medium_risk_threshold': 0.7
                }
            },
            'company_fields': [
                'name', 'registered_capital', 'establishment_date', 'business_scope', 'shareholder_structure'
            ],
            'llm': llm_config
        }
        
        # 处理数据
        processor = DataProcessor(temp_config)
        processed_data = processor.process_all_data()
        
        # 执行财务分析
        from src.models.financial_analyzer import FinancialAnalyzer
        analyzer = FinancialAnalyzer(temp_config)
        financial_data = processed_data.get('financial_data')
        
        ratios = {}
        health_assessment = {}
        insights = ""
        
        if financial_data is not None:
            ratios = analyzer.calculate_financial_ratios(financial_data)
            health_assessment = analyzer.assess_financial_health(ratios)
            insights = analyzer.generate_financial_insights(financial_data, ratios)
        
        # 执行风险评估
        from src.models.risk_assessor import RiskAssessor
        assessor = RiskAssessor(temp_config)
        business_data = processed_data.get('business_data')
        
        credit_risk = {}
        market_risk = {}
        operational_risk = {}
        overall_risk = {}
        
        if business_data is not None:
            credit_risk = assessor.assess_credit_risk(business_data)
            market_risk = assessor.assess_market_risk(business_data)
            operational_risk = assessor.assess_operational_risk(business_data)
            overall_risk = assessor.calculate_overall_risk_score(credit_risk, market_risk, operational_risk)
        
        # 清理临时上传的文件
        try:
            for filepath in audit_filepaths:
                os.remove(filepath)
        except Exception as e:
            app.logger.error(f"清理临时文件失败: {e}")
        
        # 从processed_data中获取解析的财务报表数据
        parsed_financial_data = processed_data.get('parsed_financial_data')
        
        # 检查是否获取到了真实的财务数据
        if parsed_financial_data is None or not parsed_financial_data.get('balance_sheet'):
            # 如果没有获取到真实数据，返回错误信息
            return jsonify({
                'success': False,
                'error': '无法从上传的文件中提取有效财务数据',
                'message': '请确保上传的文件包含完整的财务报表，并且格式正确'
            }), 500
        
        # 使用真实的财务数据
        financial_statements = parsed_financial_data
        
        return jsonify({
            'success': True,
            'financial_ratios': ratios,
            'financial_health': health_assessment,
            'financial_insights': insights,
            'financial_statements': financial_statements,
            'credit_risk': credit_risk,
            'market_risk': market_risk,
            'operational_risk': operational_risk,
            'overall_risk': overall_risk
        })
    except Exception as e:
        import traceback
        app.logger.error(f"处理数据API时发生错误: {str(e)}")
        app.logger.error(f"错误堆栈: {traceback.format_exc()}")
        
        # 根据错误类型提供更详细的错误信息
        error_msg = str(e)
        if "未找到财务报表表格" in error_msg:
            return jsonify({
                'success': False,
                'error': '未找到财务报表表格',
                'message': '无法从上传的PDF文件中提取财务报表表格。请检查PDF文件格式是否正确，确保包含完整的财务报表。',
                'details': error_msg
            }), 500
        elif "Request timed out" in error_msg:
            return jsonify({
                'success': False,
                'error': '大模型调用超时',
                'message': '调用大模型生成分析结果时超时。',
                'details': error_msg
            }), 500
        elif "All LLM providers failed" in error_msg or "所有LLM服务提供商调用失败" in error_msg:
            return jsonify({
                'success': False,
                'error': '大模型服务异常',
                'message': '无法连接到大模型服务，请检查配置和网络连接。',
                'details': error_msg
            }), 500
        else:
            return jsonify({
                'success': False,
                'error': '数据处理错误',
                'message': '处理数据时发生错误。请检查上传的文件格式是否正确，或稍后重试。',
                'details': error_msg
            }), 500


# 文件解析 API 端点
@app.route('/api/parse_file', methods=['POST'])
def parse_file():
    """
    解析文件，支持提取文本、表格、图像和布局分析
    支持的文件类型：PDF, Excel, Markdown, JSON
    
    参数:
    - file: 要解析的文件
    - output_format: 输出格式 (json, markdown, html)
    - use_gpu: 是否使用 GPU 推理 (true/false，仅对PDF有效)
    
    返回:
    - 结构化解析结果
    """
    try:
        # 检查是否上传了文件
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '请上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '请上传有效的文件'}), 400
        
        # 验证文件格式
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': '不支持的文件格式。支持的格式：PDF, Excel, Markdown, JSON'}), 400
        
        # 获取请求参数
        output_format = request.form.get('output_format', 'json').lower()
        use_gpu = request.form.get('use_gpu', 'false').lower() == 'true'
        
        # 保存上传的文件到临时位置
        temp_filename = get_unique_filename(file.filename)
        temp_filepath = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
        file.save(temp_filepath)
        
        try:
            # 初始化文件解析器
            from src.utils.file_parser import get_file_parser
            parser = get_file_parser(use_gpu=use_gpu)
            
            # 解析文件
            result = parser.parse_file(temp_filepath, output_format)
            
            # 根据输出格式返回结果
            if output_format == 'markdown':
                return app.response_class(
                    response=result,
                    status=200,
                    mimetype='text/markdown',
                    headers={
                        'Content-Disposition': f'attachment; filename={os.path.splitext(file.filename)[0]}.md'
                    }
                )
            elif output_format == 'html':
                return app.response_class(
                    response=result,
                    status=200,
                    mimetype='text/html',
                    headers={
                        'Content-Disposition': f'attachment; filename={os.path.splitext(file.filename)[0]}.html'
                    }
                )
            else:  # 默认返回 JSON
                return jsonify({
                    'success': True,
                    'data': result
                })
        except Exception as e:
            # 捕获所有文件解析相关错误
            error_msg = str(e)
            if 'No module named' in error_msg or 'ModuleNotFoundError' in error_msg:
                return jsonify({
                    'success': False,
                    'error': '文件解析引擎依赖缺失',
                    'message': '无法使用文件解析功能，缺少必要的依赖库',
                    'details': '请安装所需依赖：\npip install -r requirements.txt'
                }), 500
            else:
                return jsonify({
                    'success': False,
                    'error': '文件解析失败',
                    'message': f'处理文件时发生错误: {error_msg}',
                    'details': '请检查文件格式是否正确，或稍后重试'
                }), 500
        finally:
            # 清理临时文件
            if os.path.exists(temp_filepath):
                os.remove(temp_filepath)
                app.logger.info(f"已清理临时文件: {temp_filepath}")
                
    except Exception as e:
        import traceback
        app.logger.error(f"文件解析 API 错误: {str(e)}")
        app.logger.error(f"错误堆栈: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'error': f'文件解析失败: {str(e)}',
            'message': '处理文件时发生错误。请检查文件格式是否正确，或稍后重试。'
        }), 500

# 保留原有的PDF解析端点，以便向后兼容
@app.route('/api/parse_pdf', methods=['POST'])
def parse_pdf():
    """
    解析 PDF 文件（向后兼容）
    请使用新的 /api/parse_file 端点来支持更多文件类型
    """
    return parse_file()


if __name__ == '__main__':
    # 确保必要的目录存在
    os.makedirs('output', exist_ok=True)
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 运行应用 - 禁用debug模式，避免文件变化导致自动重启
    app.run(debug=False, host='0.0.0.0', port=5000)