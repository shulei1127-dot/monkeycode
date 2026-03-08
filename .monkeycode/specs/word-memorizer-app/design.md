# 背单词应用技术设计文档

Feature Name: word-memorizer-app
Updated: 2026-03-08

## Description

本应用是一款基于 Flask 框架的背单词学习网页应用，采用前后端分离架构。前端使用原生 HTML/CSS/JavaScript，实现简洁清爽的界面设计，支持夜间模式切换。后端提供 RESTful API，处理单词数据、学习进度、记忆曲线算法等核心功能。

## Architecture

```mermaid
graph TB
    subgraph Frontend
        UI[HTML/CSS/JS页面]
        JS[JavaScript交互]
    end
    
    subgraph Backend
        API[Flask REST API]
        DB[(SQLite数据库)]
        ALG[记忆曲线算法]
    end
    
    UI --> JS
    JS --> API
    API --> DB
    API --> ALG
```

## Components and Interfaces

### 后端组件

| 组件 | 功能 | 接口 |
|------|------|------|
| `app.py` | Flask应用主入口 | - |
| `routes/api.py` | API路由处理 | `/api/*` |
| `models/models.py` | 数据模型定义 | - |
| `utils/spaced_repetition.py` | 记忆曲线算法 | - |
| `utils/export.py` | 数据导出功能 | - |

### 前端页面

| 页面 | 路由 | 功能 |
|------|------|------|
| `index.html` | `/` | 首页/单词书选择 |
| `daily.html` | `/daily` | 每日学习 |
| `test.html` | `/test` | 拼写测试 |
| `review.html` | `/review` | 记忆曲线复习 |
| `profile.html` | `/profile` | 个人中心/数据导出 |

### API接口

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/wordbooks` | 获取单词书列表 |
| GET | `/api/wordbook/<id>` | 获取单词书详情 |
| POST | `/api/wordbook/select` | 选择单词书 |
| GET | `/api/daily/words` | 获取每日单词 |
| POST | `/api/daily/progress` | 更新学习进度 |
| GET | `/api/test/generate` | 生成测试题目 |
| POST | `/api/test/submit` | 提交测试答案 |
| GET | `/api/review/words` | 获取今日复习单词 |
| POST | `/api/review/update` | 更新记忆状态 |
| GET | `/api/stats` | 获取学习统计 |
| GET | `/api/export` | 导出学习数据 |

## Data Models

### 数据库表结构 (SQLite)

```python
# 用户表
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    selected_wordbook = db.Column(db.String(50))  # 已选单词书
    theme = db.Column(db.String(10), default='light')  # 主题
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 单词书表
class WordBook(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))  # 单词书名称
    level = db.Column(db.String(20))  # 难度等级
    word_count = db.Column(db.Integer)  # 单词数量

# 单词表
class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    wordbook_id = db.Column(db.Integer, db.ForeignKey('word_book.id'))
    english = db.Column(db.String(100))  # 英文单词
    phonetic = db.Column(db.String(100))  # 音标
    chinese = db.Column(db.String(200))  # 中文释义
    example = db.Column(db.Text)  # 例句

# 学习记录表
class LearningRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    word_id = db.Column(db.Integer, db.ForeignKey('word.id'))
    status = db.Column(db.String(20))  # learning/known/forgotten
    next_review = db.Column(db.DateTime)  # 下次复习时间
    review_count = db.Column(db.Integer, default=0)  # 复习次数
    correct_count = db.Column(db.Integer, default=0)  # 正确次数
    last_review = db.Column(db.DateTime)  # 最后复习时间

# 每日进度表
class DailyProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.Date)  # 日期
    words_learned = db.Column(db.Integer, default=0)  # 今日学习数
    words_reviewed = db.Column(db.Integer, default=0)  # 今日复习数
    test_score = db.Column(db.Float)  # 测试得分
```

## Memory Curve Algorithm (艾宾浩斯遗忘曲线)

```python
# 复习间隔计算 (单位: 天)
INTERVALS = {
    0: 1,    # 第一次复习: 1天后
    1: 3,    # 第二次复习: 3天后
    2: 7,    # 第三次复习: 7天后
    3: 14,   # 第四次复习: 14天后
    4: 30,   # 第五次复习: 30天后
    5: 90,   # 第六次及以后: 90天后
}

def calculate_next_review(remember_level, current_review_count):
    """
    根据记忆程度计算下次复习时间
    remember_level: 0=忘记, 1=模糊, 2=认识
    """
    if remember_level == 0:  # 忘记
        return INTERVALS[0]
    elif remember_level == 1:  # 模糊
        return INTERVALS[min(current_review_count, 2)]
    else:  # 认识
        return INTERVALS[min(current_review_count + 1, 6)]
```

## Correctness Properties

1. 用户必须先选择单词书才能开始学习
2. 每日学习单词数量默认为 20 个新词
3. 测试题目从用户已学习的单词中随机抽取 10 个
4. 复习功能仅显示需要当日复习的单词
5. 主题设置存储在用户资料中，跨会话保持
6. 导出的 CSV 文件包含: 日期、单词、记忆状态、复习次数

## Error Handling

| 场景 | 处理方式 |
|------|----------|
| 数据库连接失败 | 返回500错误，显示"服务暂时不可用" |
| 用户未选择单词书 | 重定向到单词书选择页面 |
| 导出文件为空 | 显示"暂无学习数据"提示 |
| API请求参数错误 | 返回400错误，说明具体错误原因 |

## Test Strategy

### 后端单元测试
- 测试记忆曲线算法正确性
- 测试数据模型CRUD操作
- 测试API接口响应

### 前端功能测试
- 测试主题切换功能
- 测试页面导航
- 测试学习流程完整性

## References

- Flask: https://flask.palletsprojects.com/
- SQLite: https://www.sqlite.org/
