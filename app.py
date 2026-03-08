import os
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import csv
import io

app = Flask(__name__)
app.config['SECRET_KEY'] = 'word-memorizer-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///wordmemorizer.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==================== Models ====================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, default='default_user')
    selected_wordbook = db.Column(db.String(50))
    theme = db.Column(db.String(10), default='light')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class WordBook(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    level = db.Column(db.String(20))
    word_count = db.Column(db.Integer)

class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    wordbook_id = db.Column(db.Integer, db.ForeignKey('word_book.id'))
    english = db.Column(db.String(100))
    phonetic = db.Column(db.String(100))
    chinese = db.Column(db.String(200))
    example = db.Column(db.Text)

class LearningRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, default=1)
    word_id = db.Column(db.Integer, db.ForeignKey('word.id'))
    status = db.Column(db.String(20), default='learning')
    next_review = db.Column(db.DateTime, default=datetime.utcnow)
    review_count = db.Column(db.Integer, default=0)
    correct_count = db.Column(db.Integer, default=0)
    last_review = db.Column(db.DateTime, default=datetime.utcnow)

class DailyProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, default=1)
    date = db.Column(db.Date, default=datetime.utcnow().date)
    words_learned = db.Column(db.Integer, default=0)
    words_reviewed = db.Column(db.Integer, default=0)
    test_score = db.Column(db.Float, default=0.0)

# ==================== Memory Curve Algorithm ====================

INTERVALS = [1, 3, 7, 14, 30, 90]

def calculate_next_review(remember_level, current_review_count):
    if remember_level == 0:
        return datetime.utcnow() + timedelta(days=1)
    elif remember_level == 1:
        idx = min(current_review_count, 2)
        return datetime.utcnow() + timedelta(days=INTERVALS[idx])
    else:
        idx = min(current_review_count + 1, 5)
        return datetime.utcnow() + timedelta(days=INTERVALS[idx])

# ==================== Routes ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/daily')
def daily():
    return render_template('daily.html')

@app.route('/test')
def test():
    return render_template('test.html')

@app.route('/review')
def review():
    return render_template('review.html')

@app.route('/profile')
def profile():
    return render_template('profile.html')

# ==================== API Routes ====================

@app.route('/api/wordbooks', methods=['GET'])
def get_wordbooks():
    wordbooks = WordBook.query.all()
    return jsonify([{
        'id': wb.id,
        'name': wb.name,
        'level': wb.level,
        'word_count': wb.word_count
    } for wb in wordbooks])

@app.route('/api/wordbook/<int:id>', methods=['GET'])
def get_wordbook(id):
    wb = WordBook.query.get(id)
    if not wb:
        return jsonify({'error': 'Word book not found'}), 404
    words = Word.query.filter_by(wordbook_id=id).limit(5).all()
    return jsonify({
        'id': wb.id,
        'name': wb.name,
        'level': wb.level,
        'word_count': wb.word_count,
        'sample_words': [{
            'english': w.english,
            'chinese': w.chinese
        } for w in words]
    })

@app.route('/api/wordbook/select', methods=['POST'])
def select_wordbook():
    data = request.json
    user = User.query.first()
    if not user:
        user = User(username='default_user')
        db.session.add(user)
    user.selected_wordbook = str(data.get('wordbook_id'))
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/user', methods=['GET'])
def get_user():
    user = User.query.first()
    if not user:
        user = User(username='default_user')
        db.session.add(user)
        db.session.commit()
    return jsonify({
        'selected_wordbook': user.selected_wordbook,
        'theme': user.theme
    })

@app.route('/api/user/theme', methods=['POST'])
def update_theme():
    data = request.json
    user = User.query.first()
    if not user:
        user = User(username='default_user')
        db.session.add(user)
    user.theme = data.get('theme', 'light')
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/daily/words', methods=['GET'])
def get_daily_words():
    user = User.query.first()
    if not user or not user.selected_wordbook:
        return jsonify({'error': 'Please select a word book first'}), 400
    
    wordbook_id = int(user.selected_wordbook)
    learned_words = LearningRecord.query.filter_by(user_id=user.id).all()
    learned_word_ids = [r.word_id for r in learned_words]
    
    new_words = Word.query.filter(
        Word.wordbook_id == wordbook_id,
        ~Word.id.in_(learned_word_ids) if learned_word_ids else True
    ).limit(20).all()
    
    today = datetime.utcnow().date()
    progress = DailyProgress.query.filter_by(user_id=user.id, date=today).first()
    
    return jsonify({
        'words': [{
            'id': w.id,
            'english': w.english,
            'phonetic': w.phonetic,
            'chinese': w.chinese,
            'example': w.example
        } for w in new_words],
        'progress': progress.words_learned if progress else 0
    })

@app.route('/api/daily/progress', methods=['POST'])
def update_daily_progress():
    user = User.query.first()
    data = request.json
    word_ids = data.get('word_ids', [])
    
    today = datetime.utcnow().date()
    progress = DailyProgress.query.filter_by(user_id=user.id, date=today).first()
    if not progress:
        progress = DailyProgress(user_id=user.id, date=today)
        db.session.add(progress)
    
    progress.words_learned = len(word_ids)
    
    for word_id in word_ids:
        record = LearningRecord.query.filter_by(user_id=user.id, word_id=word_id).first()
        if not record:
            record = LearningRecord(user_id=user.id, word_id=word_id)
            db.session.add(record)
        record.status = 'learning'
        record.last_review = datetime.utcnow()
        record.next_review = calculate_next_review(2, 0)
        record.review_count += 1
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/test/generate', methods=['GET'])
def generate_test():
    user = User.query.first()
    if not user or not user.selected_wordbook:
        return jsonify({'error': 'Please select a word book first'}), 400
    
    learned = LearningRecord.query.filter_by(user_id=user.id).all()
    if len(learned) < 5:
        return jsonify({'error': 'Need at least 5 learned words to take test'}), 400
    
    import random
    test_records = random.sample(learned, min(10, len(learned)))
    
    test_words = []
    for record in test_records:
        word = Word.query.get(record.word_id)
        test_words.append({
            'id': word.id,
            'chinese': word.chinese,
            'example': word.example,
            'correct_english': word.english
        })
    
    return jsonify({'tests': test_words})

@app.route('/api/test/submit', methods=['POST'])
def submit_test():
    user = User.query.first()
    data = request.json
    answers = data.get('answers', [])
    
    correct = 0
    wrong_words = []
    
    for answer in answers:
        word_id = answer.get('word_id')
        user_answer = answer.get('answer', '').strip().lower()
        word = Word.query.get(word_id)
        
        if word and user_answer == word.english.lower():
            correct += 1
            record = LearningRecord.query.filter_by(user_id=user.id, word_id=word_id).first()
            if record:
                record.correct_count += 1
                record.status = 'known'
        else:
            wrong_words.append(word.english if word else '')
    
    total = len(answers)
    score = (correct / total * 100) if total > 0 else 0
    
    today = datetime.utcnow().date()
    progress = DailyProgress.query.filter_by(user_id=user.id, date=today).first()
    if not progress:
        progress = DailyProgress(user_id=user.id, date=today)
        db.session.add(progress)
    progress.test_score = score
    
    db.session.commit()
    
    return jsonify({
        'correct': correct,
        'total': total,
        'score': score,
        'wrong_words': wrong_words
    })

@app.route('/api/review/words', methods=['GET'])
def get_review_words():
    user = User.query.first()
    if not user:
        return jsonify({'words': []})
    
    now = datetime.utcnow()
    review_records = LearningRecord.query.filter(
        LearningRecord.user_id == user.id,
        LearningRecord.next_review <= now
    ).limit(20).all()
    
    words = []
    for record in review_records:
        word = Word.query.get(record.word_id)
        if word:
            words.append({
                'id': word.id,
                'english': word.english,
                'phonetic': word.phonetic,
                'chinese': word.chinese,
                'example': word.example,
                'review_count': record.review_count
            })
    
    return jsonify({'words': words})

@app.route('/api/review/update', methods=['POST'])
def update_review():
    user = User.query.first()
    data = request.json
    word_id = data.get('word_id')
    remember_level = data.get('remember_level', 2)
    
    record = LearningRecord.query.filter_by(user_id=user.id, word_id=word_id).first()
    if not record:
        record = LearningRecord(user_id=user.id, word_id=word_id)
        db.session.add(record)
    
    record.review_count += 1
    record.last_review = datetime.utcnow()
    record.next_review = calculate_next_review(remember_level, record.review_count)
    
    if remember_level == 0:
        record.status = 'forgotten'
    elif remember_level == 1:
        record.status = 'learning'
    else:
        record.status = 'known'
    
    today = datetime.utcnow().date()
    progress = DailyProgress.query.filter_by(user_id=user.id, date=today).first()
    if not progress:
        progress = DailyProgress(user_id=user.id, date=today)
        db.session.add(progress)
    progress.words_reviewed += 1
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    user = User.query.first()
    if not user:
        return jsonify({
            'total_learned': 0,
            'streak_days': 0,
            'today_learned': 0,
            'today_reviewed': 0,
            'test_score': 0
        })
    
    total_learned = LearningRecord.query.filter_by(user_id=user.id).count()
    
    today = datetime.utcnow().date()
    today_progress = DailyProgress.query.filter_by(user_id=user.id, date=today).first()
    
    progress_list = DailyProgress.query.filter_by(user_id=user.id).order_by(DailyProgress.date.desc()).limit(30).all()
    streak_days = 0
    check_date = today
    for p in progress_list:
        if p.date == check_date:
            streak_days += 1
            check_date -= timedelta(days=1)
        else:
            break
    
    return jsonify({
        'total_learned': total_learned,
        'streak_days': streak_days,
        'today_learned': today_progress.words_learned if today_progress else 0,
        'today_reviewed': today_progress.words_reviewed if today_progress else 0,
        'test_score': today_progress.test_score if today_progress else 0
    })

@app.route('/api/export', methods=['GET'])
def export_data():
    user = User.query.first()
    if not user:
        return jsonify({'error': 'No data to export'}), 400
    
    records = LearningRecord.query.filter_by(user_id=user.id).all()
    if not records:
        return jsonify({'error': 'No data to export'}), 400
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Word', 'Phonetic', 'Chinese', 'Status', 'Review Count', 'Correct Count'])
    
    for record in records:
        word = Word.query.get(record.word_id)
        if word:
            writer.writerow([
                record.last_review.strftime('%Y-%m-%d') if record.last_review else '',
                word.english,
                word.phonetic,
                word.chinese,
                record.status,
                record.review_count,
                record.correct_count
            ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'word_learning_data_{datetime.utcnow().strftime("%Y%m%d")}.csv'
    )

# ==================== Initialize Database ====================

def init_db():
    with app.app_context():
        db.create_all()
        
        if WordBook.query.count() == 0:
            wordbooks = [
                WordBook(name='CET-4 词汇', level='easy', word_count=1500),
                WordBook(name='CET-6 词汇', level='medium', word_count=2000),
                WordBook(name='IELTS 词汇', level='hard', word_count=3000),
                WordBook(name='GRE 词汇', level='expert', word_count=3500),
                WordBook(name='日常英语', level='easy', word_count=800)
            ]
            db.session.add_all(wordbooks)
            
            sample_words = {
                'CET-4 词汇': [
                    ('abandon', '/əˈbændən/', '放弃；遗弃', 'He abandoned his wife and children.'),
                    ('ability', '/əˈbɪləti/', '能力', 'She has the ability to speak three languages.'),
                    ('able', '/ˈeɪbl/', '能够的', 'I am able to finish this task.'),
                    ('about', '/əˈbaʊt/', '关于', 'What is this book about?'),
                    ('above', '/əˈbʌv/', '在...上面', 'The bird flew above the clouds.'),
                    ('abroad', '/əˈbrɔːd/', '在国外', 'She went abroad to study.'),
                    ('absence', '/ˈæbsəns/', '缺席；不在', 'His absence was noted.'),
                    ('absolute', '/ˈæbsəluːt/', '绝对的', 'It is an absolute necessity.'),
                    ('accept', '/əkˈsept/', '接受', 'Please accept my apology.'),
                    ('access', '/ˈækses/', '进入；访问', 'The building has wheelchair access.'),
                ],
                'CET-6 词汇': [
                    ('abundant', '/əˈbʌndənt/', '丰富的', 'The country has abundant natural resources.'),
                    ('academic', '/ˌækəˈdemɪk/', '学术的', 'She has an impressive academic background.'),
                    ('accelerate', '/əkˈseləreɪt/', '加速', 'The car accelerated smoothly.'),
                    ('accomplish', '/əˈkʌmplɪʃ/', '完成', 'We accomplished our mission.'),
                    ('accurate', '/ˈækjərət/', '准确的', 'She gave an accurate description.'),
                    ('achieve', '/əˈtʃiːv/', '达到', 'He；获得 achieved great success.'),
                    ('acquire', '/əˈkwaɪər/', '获得', 'She acquired a new skill.'),
                    ('adapt', '/əˈdæpt/', '适应；改编', 'The movie was adapted from a novel.'),
                    ('adequate', '/ˈædikwət/', '足够的', 'We need adequate time to prepare.'),
                    ('adjacent', '/əˈdʒeɪsnt/', '邻近的', 'The hotel is adjacent to the station.'),
                ],
                'IELTS 词汇': [
                    ('accommodate', '/əˈkɒmədeɪt/', '容纳；适应', 'The hotel can accommodate 500 guests.'),
                    ('acknowledge', '/əkˈnɒlɪdʒ/', '承认；答谢', 'She acknowledged her mistake.'),
                    ('acquire', '/əˈkwaɪər/', '获得', 'He has acquired a good knowledge of Chinese.'),
                    ('adequate', '/ˈædikwət/', '适当的', 'We need adequate time to complete this.'),
                    ('advocate', '/ˈædvəkeɪt/', '提倡；律师', 'He advocates for environmental protection.'),
                    ('aesthetic', '/iːsˈθetɪk/', '美学的', 'The building has great aesthetic value.'),
                    ('affiliate', '/əˈfɪliət/', '附属；使隶属', 'The company is affiliated with a larger corporation.'),
                    ('aggregate', '/ˈæɡrɪɡət/', '聚集；合计', 'The data was aggregated from multiple sources.'),
                    ('allege', '/əˈledʒ/', '宣称', 'He alleged that he was innocent.'),
                    ('allocate', '/ˈæləkeɪt/', '分配', 'The budget was allocated to different departments.'),
                ],
                'GRE 词汇': [
                    ('aberrant', '/æˈberənt/', '异常的', 'The experiment showed aberrant behavior.'),
                    ('abstemious', '/æbˈstiːmiəs/', '有节制的', 'He lived an abstemious life.'),
                    ('accolade', '/ˈækəleɪd/', '赞扬', 'The film received widespread accolades.'),
                    ('acerbic', '/əˈsɜːrbɪk/', '尖酸的', 'Her acerbic wit made her popular.'),
                    ('acquiesce', '/ˌækwiˈes/', '默许', 'He acquiesced to their demands.'),
                    ('acrimony', '/ˈækrɪmoʊni/', '刻薄', 'The divorce was settled without acrimony.'),
                    ('admonish', '/ədˈmɒnɪʃ/', '警告', 'She admonished him for his mistake.'),
                    ('aesthetic', '/iːsˈθetɪk/', '美学的', 'They have different aesthetic preferences.'),
                    ('affable', '/ˈæfəbl/', '和蔼的', 'He is affable and easy to talk to.'),
                    ('aggrandize', '/əˈɡrændaɪz/', '增大；夸大', 'He tries to aggrandize his achievements.'),
                ],
                '日常英语': [
                    ('hello', '/həˈloʊ/', '你好', 'Hello, how are you?'),
                    ('goodbye', '/ˌɡʊdˈbaɪ/', '再见', 'Goodbye, see you tomorrow!'),
                    ('please', '/pliːz/', '请', 'Please help me with this.'),
                    ('thank you', '/θæŋk juː/', '谢谢你', 'Thank you for your help.'),
                    ('sorry', '/ˈsɒri/', '对不起', 'Sorry, I am late.'),
                    ('welcome', '/ˈwelkəm/', '欢迎', 'Welcome to our home!'),
                    ('excuse me', '/ɪkˈskjuːz miː/', '打扰一下', 'Excuse me, where is the station?'),
                    ('help', '/help/', '帮助', 'Can you help me?'),
                    ('water', '/ˈwɔːtər/', '水', 'I want to drink some water.'),
                    ('food', '/fuːd/', '食物', 'The food is delicious.'),
                ]
            }
            
            for wb in wordbooks:
                db.session.flush()
                words_data = sample_words.get(wb.name, [])
                for english, phonetic, chinese, example in words_data:
                    word = Word(
                        wordbook_id=wb.id,
                        english=english,
                        phonetic=phonetic,
                        chinese=chinese,
                        example=example
                    )
                    db.session.add(word)
            
            db.session.commit()
            print('Database initialized with sample data!')

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=3001, debug=True)
