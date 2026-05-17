"""
日志配置模块 - 类似 Java 的 logback.xml
支持：
- 日志格式配置
- 按时间/大小滚动
- 日志级别设置
- 多输出目标（文件+控制台）
- 用户上下文（每条日志包含用户ID）
"""

import logging
import logging.config
import os
from datetime import datetime
from contextvars import ContextVar
from typing import Optional

_current_user_id: ContextVar[Optional[str]] = ContextVar('user_id', default=None)

def set_user_id(user_id: Optional[str]):
    """设置当前请求的用户ID"""
    _current_user_id.set(user_id)

def get_user_id() -> Optional[str]:
    """获取当前请求的用户ID"""
    return _current_user_id.get()

class UserIdFilter(logging.Filter):
    """日志过滤器，自动注入用户ID到日志记录"""
    def filter(self, record):
        record.user_id = get_user_id() or 'anonymous'
        return True

def setup_logging(log_dir='logs', app_name='hydroremind'):
    """
    配置日志系统
    
    :param log_dir: 日志目录
    :param app_name: 应用名称
    """
    os.makedirs(log_dir, exist_ok=True)
    
    current_date = datetime.now().strftime('%Y%m%d')
    
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - [user:%(user_id)s] - %(module)s:%(lineno)d - %(message)s'
    LOG_FORMAT_SHORT = '%(asctime)s - %(levelname)s - [user:%(user_id)s] - %(message)s'
    
    logging.config.dictConfig({
        'version': 1,
        'disable_existing_loggers': False,
        
        'formatters': {
            'detailed': {
                'format': LOG_FORMAT,
                'datefmt': '%Y-%m-%d %H:%M:%S'
            },
            'simple': {
                'format': LOG_FORMAT_SHORT,
                'datefmt': '%H:%M:%S'
            }
        },
        
        'filters': {
            'user_id_filter': {
                '()': UserIdFilter
            }
        },
        
        'handlers': {
            # 控制台输出
            'console': {
                'class': 'logging.StreamHandler',
                'level': 'INFO',
                'formatter': 'simple',
                'stream': 'ext://sys.stdout',
                'filters': ['user_id_filter']
            },
            
            # 应用日志文件（按日期滚动）
            'app_file': {
                'class': 'logging.handlers.TimedRotatingFileHandler',
                'filename': os.path.join(log_dir, f'{app_name}.log'),
                'level': 'DEBUG',
                'formatter': 'detailed',
                'when': 'midnight',        # 每天午夜滚动
                'interval': 1,            # 间隔1天
                'backupCount': 7,         # 保留7个备份
                'encoding': 'utf-8',
                'utc': False,
                'filters': ['user_id_filter']
            },
            
            # 错误日志文件（按大小滚动）
            'error_file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'filename': os.path.join(log_dir, f'{app_name}_error.log'),
                'level': 'ERROR',
                'formatter': 'detailed',
                'maxBytes': 10 * 1024 * 1024,  # 10MB
                'backupCount': 5,              # 保留5个备份
                'encoding': 'utf-8',
                'filters': ['user_id_filter']
            },
            
            # 请求日志文件（按日期滚动）
            'access_file': {
                'class': 'logging.handlers.TimedRotatingFileHandler',
                'filename': os.path.join(log_dir, f'{app_name}_access.log'),
                'level': 'INFO',
                'formatter': 'detailed',
                'when': 'midnight',
                'interval': 1,
                'backupCount': 7,
                'encoding': 'utf-8',
                'utc': False,
                'filters': ['user_id_filter']
            }
        },
        
        'loggers': {
            # 根日志器
            '': {
                'handlers': ['console', 'app_file', 'error_file'],
                'level': 'DEBUG',
                'propagate': False
            },
            
            # 应用日志器
            'app': {
                'handlers': ['console', 'app_file'],
                'level': 'DEBUG',
                'propagate': False
            },
            
            # 请求日志器
            'access': {
                'handlers': ['access_file'],
                'level': 'INFO',
                'propagate': False
            },
            
            # SQLAlchemy 日志器
            'sqlalchemy': {
                'handlers': ['app_file'],
                'level': 'WARNING',
                'propagate': False
            },
            
            # Uvicorn 日志器
            'uvicorn': {
                'handlers': ['console', 'app_file'],
                'level': 'INFO',
                'propagate': False
            },
            
            'uvicorn.access': {
                'handlers': ['access_file'],
                'level': 'INFO',
                'propagate': False
            }
        }
    })
    
    return logging.getLogger(app_name)