"""
配置文件，用于设置 API 接口和其他参数。
"""
import os

# API 配置
API_CONFIG = {
    # 识别 API 的 URL（使用公网IP或localhost）
    'api_url': os.environ.get('FORMULA_API_URL', 'http://42.194.146.142:8000/api/v1/formula/recognize'),
    # 请求超时时间（秒）
    'api_timeout': int(os.environ.get('FORMULA_API_TIMEOUT', 30)),
    # API 密钥（必要）
    'api_key': os.environ.get('FORMULA_API_KEY', ''),
}

# 应用配置
APP_CONFIG = {
    'window_title': 'Formula Recognition (API)',
    'window_size': (500, 300),
    'window_position': (300, 300),
}