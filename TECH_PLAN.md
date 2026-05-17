# HydroRemind 技术方案

> **版本：** v1.0（已实现）
> **日期：** 2026-05-14

---

## 一、技术架构

### 1.1 架构选择：前后端分离 + Python Flask 后端

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| **前端** | HTML5 + CSS3 + Vanilla JS | 纯前端 SPA，无框架依赖 |
| **后端** | Python 3.11+ + Flask | 轻量级 REST API |
| **数据库** | MySQL 8.0+ | 关系型数据库，支持多用户并发 |
| **ORM** | SQLAlchemy | Python ORM，支持 SQLite |
| **认证** | JWT | 无状态认证，90天过期 |

**技术选型理由：**
- Flask 最轻量，适合个人/家庭项目快速开发
- SQLite 零配置，开箱即用，适合单机场景
- SQLAlchemy 提供 ORM 抽象，便于后续扩展

### 1.2 项目结构

```
drink-water/
├── backend/
│   ├── app.py              # Flask 主应用入口
│   ├── models.py           # 数据库模型定义
│   ├── config.py           # 配置文件（开发/生产环境）
│   ├── migrate_db.py       # 数据库迁移脚本
│   ├── requirements.txt    # Python 依赖列表
│   ├── .env                # 环境变量配置
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py         # 认证路由（注册/登录）
│   │   ├── user.py         # 用户管理路由
│   │   ├── records.py      # 饮水记录路由
│   │   ├── family.py       # 家庭组路由
│   │   └── stats.py        # 统计数据路由
│   └── utils/
│       ├── __init__.py
│       └── jwt_utils.py    # JWT 工具函数
│
├── frontend/
│   ├── index.html          # 单页应用入口
│   ├── css/
│   │   ├── styles.css      # 主样式文件
│   │   ├── theme.css       # 主题变量
│   │   └── animations.css  # 动画效果
│   └── js/
│       ├── app.js          # 应用入口，初始化
│       ├── router.js       # Hash 路由管理
│       ├── api.js          # API 调用封装
│       ├── store.js        # 全局状态管理
│       ├── components/
│       │   ├── ring.js     # 进度圆环组件
│       │   ├── water.js    # 水波动画组件
│       │   ├── toast.js    # 提示弹窗组件
│       │   ├── calendar.js # 日历组件
│       │   ├── character.js # 角色动画组件
│       │   └── familySelector.js # 家庭选择器组件
│       └── pages/
│           ├── auth.js     # 登录/注册页
│           ├── home.js     # 首页
│           ├── stats.js    # 统计页
│           ├── history.js  # 历史页
│           ├── family.js   # 家庭页
│           └── settings.js # 设置页
│
├── instance/
│   └── hydroremind.db      # SQLite 数据库文件
└── restart.sh              # 重启脚本
```

---

## 二、后端设计（Flask + MySQL）

### 2.1 数据库配置

```python
# config.py
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-change-in-production'
    
    # MySQL 配置（从环境变量读取）
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///hydroremind.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT 配置 - 90天过期
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = 90 * 24 * 60 * 60  # 90天
```

### 2.2 数据库模型

**User 模型（users 表）：**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | String(36) | PRIMARY KEY | UUID 主键 |
| name | String(50) | NOT NULL | 用户名 |
| email | String(120) | UNIQUE, NOT NULL | 邮箱 |
| password_hash | String(256) | NOT NULL | 密码哈希 |
| avatar | String(10) | DEFAULT '💧' | Emoji 头像 |
| daily_goal | Integer | DEFAULT 2000 | 每日目标(ml) |
| cup_size | Integer | DEFAULT 250 | 默认杯容量(ml) |
| reminder_interval | Integer | DEFAULT 60 | 提醒间隔(分钟) |
| reminder_enabled | Boolean | DEFAULT True | 提醒开关 |
| active_hours_start | Time | DEFAULT 08:00 | 活跃时段开始 |
| active_hours_end | Time | DEFAULT 22:00 | 活跃时段结束 |
| is_child | Boolean | DEFAULT False | 是否儿童 |
| parent_id | String(36) | FOREIGN KEY | 家长ID |
| family_id | Integer | FOREIGN KEY | 家庭组ID |
| role | String(20) | DEFAULT 'member' | 角色(admin/member) |
| last_login | DateTime | NULLABLE | 最后登录时间 |
| token_expire | DateTime | NULLABLE | Token过期时间 |
| consecutive_days | Integer | DEFAULT 0 | 连续登录天数 |
| created_at | DateTime | DEFAULT NOW() | 创建时间 |
| updated_at | DateTime | DEFAULT NOW() ON UPDATE NOW() | 更新时间 |

**WaterRecord 模型（water_records 表）：**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | String(36) | PRIMARY KEY | UUID 主键 |
| user_id | String(36) | FOREIGN KEY, NOT NULL | 用户ID |
| amount | Integer | NOT NULL | 饮水量(ml) |
| timestamp | DateTime | DEFAULT NOW() | 记录时间 |
| deleted_at | DateTime | NULLABLE | 软删除标记 |

**FamilyGroup 模型（family_groups 表）：**

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | Integer | PRIMARY KEY AUTOINCREMENT | 主键 |
| name | String(50) | DEFAULT '我的家庭' | 家庭名称 |
| invite_code | String(8) | UNIQUE | 邀请码 |
| owner_id | String(36) | NOT NULL | 创建者ID |
| created_at | DateTime | DEFAULT NOW() | 创建时间 |

### 2.3 API 接口设计

| 模块 | 接口路径 | HTTP方法 | 认证 | 说明 |
|------|----------|----------|------|------|
| **认证** | `/api/auth/register` | POST | ❌ | 用户注册 |
| **认证** | `/api/auth/login` | POST | ❌ | 用户登录，返回JWT |
| **用户** | `/api/user/me` | GET | ✅ | 获取当前用户信息 |
| **用户** | `/api/user/profile` | PUT | ✅ | 更新用户资料 |
| **记录** | `/api/records` | POST | ✅ | 添加饮水记录 |
| **记录** | `/api/records/today` | GET | ✅ | 获取今日记录 |
| **记录** | `/api/records/:id` | DELETE | ✅ | 删除记录 |
| **记录** | `/api/records/undo` | POST | ✅ | 撤销最近记录 |
| **统计** | `/api/stats/weekly` | GET | ✅ | 周统计数据 |
| **统计** | `/api/stats/monthly` | GET | ✅ | 月统计数据 |
| **统计** | `/api/stats/overview` | GET | ✅ | 概览统计 |
| **家庭** | `/api/family/group` | POST | ✅ | 创建家庭组 |
| **家庭** | `/api/family/join` | POST | ✅ | 加入家庭组 |
| **家庭** | `/api/family/members` | GET | ✅ | 获取家庭成员 |
| **家庭** | `/api/family/members` | POST | ✅ | 添加家庭成员 |
| **家庭** | `/api/family/members/:id` | DELETE | ✅ | 删除家庭成员 |
| **家庭** | `/api/family/leave` | POST | ✅ | 退出家庭组 |

### 2.4 JWT 认证流程

**JWT 生成：**
```python
# utils/jwt_utils.py
import jwt
from datetime import datetime, timedelta

def generate_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(days=90),  # 90天过期
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')
```

**认证装饰器：**
```python
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or not token.startswith('Bearer '):
            return jsonify({'error': 'Token缺失'}), 401
        
        try:
            data = jwt.decode(token[7:], JWT_SECRET_KEY, algorithms=['HS256'])
            current_user = User.query.get(data['user_id'])
            if not current_user:
                return jsonify({'error': '用户不存在'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token无效'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated
```

### 2.5 登录逻辑（含连续登录奖励）

```python
@auth_bp.route('/login', methods=['POST'])
def login():
    # 验证邮箱密码
    user = User.query.filter_by(email=email).first()
    
    now = datetime.utcnow()
    
    # 连续登录判断
    if user.last_login:
        last_login_date = user.last_login.date()
        today = now.date()
        
        if today > last_login_date:
            # 判断是否连续
            if (today - last_login_date).days == 1:
                user.consecutive_days += 1
            else:
                user.consecutive_days = 1
            
            # 每天登录延长1天过期时间
            if user.token_expire:
                user.token_expire += timedelta(days=1)
            else:
                user.token_expire = now + timedelta(days=90)
    else:
        user.token_expire = now + timedelta(days=90)
        user.consecutive_days = 1
    
    user.last_login = now
    db.session.commit()
    
    return jsonify({
        'token': generate_token(user.id),
        'user': user_info
    })
```

---

## 三、前端架构

### 3.1 核心模块

| 文件 | 职责 | 说明 |
|------|------|------|
| app.js | 应用入口 | 初始化路由、状态、监听 |
| router.js | 路由管理 | Hash路由，页面切换 |
| api.js | API封装 | 统一处理JWT、错误、请求 |
| store.js | 状态管理 | 全局状态订阅/更新 |

### 3.2 状态管理（store.js）

```javascript
const store = {
  state: {
    currentUser: null,
    records: [],
    todayTotal: 0,
    todayGoal: 2000
  },
  
  listeners: [],
  
  subscribe(fn) {
    this.listeners.push(fn);
  },
  
  update(newState) {
    this.state = { ...this.state, ...newState };
    this.listeners.forEach(fn => fn(this.state));
  },
  
  setRecords(records, data) {
    this.state.records = records;
    this.state.todayTotal = data.total;
    this.state.todayGoal = data.goal;
  }
};
```

### 3.3 API 封装（api.js）

```javascript
var api = {
  token: localStorage.getItem('hydroremind_token'),
  
  request: function(endpoint, options) {
    var url = '/api' + endpoint;
    var headers = { 'Content-Type': 'application/json' };
    
    if (this.token) {
      headers['Authorization'] = 'Bearer ' + this.token;
    }
    
    return fetch(url, {
      method: options.method || 'GET',
      headers: headers,
      body: options.body ? JSON.stringify(options.body) : null
    }).then(function(response) {
      var contentType = response.headers.get('content-type');
      if (!contentType || !contentType.includes('application/json')) {
        throw new Error('服务器返回非JSON响应');
      }
      return response.json();
    });
  },
  
  // ... 具体API方法
};
```

### 3.4 路由系统（router.js）

```javascript
const routes = {
  '': 'home',
  '#/home': 'home',
  '#/stats': 'stats',
  '#/history': 'history',
  '#/family': 'family',
  '#/settings': 'settings'
};

function handleRoute() {
  const hash = window.location.hash || '';
  const page = routes[hash] || 'home';
  
  // 切换页面
  renderPage(page);
  
  // 更新导航高亮
  updateNavHighlight(page);
}

window.addEventListener('hashchange', handleRoute);
```

---

## 四、核心组件设计

### 4.1 进度圆环（ring.js）

**功能：**
- 显示今日完成百分比
- 颜色渐变：蓝色→绿色→金色
- 中心显示完成量/目标量
- 平滑动画过渡

**实现方式：** SVG + CSS transition

### 4.2 家庭选择器（familySelector.js）

**功能：**
- 显示家庭成员列表
- 支持切换查看不同成员
- 儿童成员显示👶标识
- 跨页面同步状态

**实现方式：** 全局状态 + 事件监听

### 4.3 提示组件（toast.js）

**功能：**
- 成功/错误/信息提示
- 自动消失
- 支持自定义消息

---

## 五、数据库表关系图

```
┌─────────────────┐      ┌───────────────────┐      ┌─────────────────┐
│    users        │      │   water_records   │      │ family_groups   │
├─────────────────┤      ├───────────────────┤      ├─────────────────┤
│ id (PK)         │<─────│ user_id (FK)      │      │ id (PK)         │
│ name            │      │ amount            │      │ name            │
│ email           │      │ timestamp         │      │ invite_code     │
│ password_hash   │      │ deleted_at        │      │ owner_id        │
│ daily_goal      │      └───────────────────┘      │ created_at      │
│ family_id (FK) ─┼────>                            └─────────────────┘
│ role            │
└─────────────────┘
```

---

## 六、部署方案

### 6.1 开发环境

```bash
# 进入后端目录
cd drink-water/backend

# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
python app.py

# 访问地址
http://localhost:3000
```

### 6.2 依赖清单

```txt
# requirements.txt
Flask==3.0.0
Flask-SQLAlchemy==3.1.1
Flask-JWT-Extended==4.6.0
Flask-CORS==4.0.0
python-dotenv==1.0.0
```

### 6.3 环境变量（.env）

```env
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-here
```

---

## 七、安全注意事项

| 风险点 | 防范措施 |
|--------|----------|
| SQL注入 | 使用 SQLAlchemy ORM，参数化查询 |
| XSS攻击 | 前端数据渲染时进行转义 |
| JWT泄露 | Token存储在localStorage，HTTPS传输 |
| 密码泄露 | 使用 Werkzeug 安全哈希，不存储明文 |
| 越权访问 | API层验证用户权限，家庭成员校验 |

---

## 八、功能实现状态

| 阶段 | 功能模块 | 状态 |
|------|----------|------|
| **Phase 1** | 用户认证（注册/登录） | ✅ 已完成 |
| **Phase 2** | 饮水记录（添加/删除） | ✅ 已完成 |
| **Phase 3** | 进度可视化（圆环/统计） | ✅ 已完成 |
| **Phase 4** | 家庭管理（创建/加入/成员） | ✅ 已完成 |
| **Phase 5** | 历史记录（日历/导出） | ✅ 已完成 |
| **Phase 6** | 个性化设置 | ✅ 已完成 |

---

## 九、代码规范

### 9.1 命名规范

- **Python**：snake_case（变量/函数），PascalCase（类）
- **JavaScript**：camelCase（变量/函数），PascalCase（类）
- **CSS**：kebab-case

### 9.2 注释规范

- Python：使用 docstring 描述函数/类
- JavaScript：使用 JSDoc 风格注释
- 复杂逻辑添加必要注释

### 9.3 错误处理

- API 返回统一错误格式：`{ "error": "message" }`
- 前端统一捕获并展示错误提示
- 后端使用 try-except 处理异常