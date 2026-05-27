# --- Imports & App Setup ---
import os
from flask import Flask, request, render_template, redirect, url_for, send_file, jsonify
from werkzeug.utils import secure_filename
from ocr_module import extract_text
from nlp_module import parse_questions
import openai
from io import BytesIO
from docx import Document
try:
    from fpdf import FPDF
except ImportError:
    FPDF = None

openai.api_key = os.getenv('OPENAI_API_KEY', 'your_openai_api_key_here')
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
quizzes = {}
quiz_history = []  # List of dicts: {quiz_id, score, total, timestamp, subject, prompt, difficulty, qtype}

# --- Prompt-based Quiz Generation ---
@app.route('/prompt_quiz', methods=['GET', 'POST'])
def prompt_quiz():
    if request.method == 'POST':
        subject = request.form.get('subject', '').strip()
        prompt = request.form.get('prompt', '').strip()
        num_questions = int(request.form.get('num_questions', 10))
        difficulty = request.form.get('difficulty', 'Medium')
        qtype = request.form.get('qtype', 'MCQ')
        if not prompt or not subject or num_questions < 1:
            return render_template('feature_placeholder.html', title='Prompt Quiz', message='Please enter all required fields.')
        # Generate questions using AI with extra parameters
        questions = generate_questions_from_prompt_advanced(subject, prompt, num_questions, difficulty, qtype)
        quiz_id = len(quizzes) + 1
        quizzes[quiz_id] = {'questions': questions, 'subject': subject, 'prompt': prompt, 'difficulty': difficulty, 'qtype': qtype}
        return redirect(url_for('quiz', quiz_id=quiz_id))
    return render_template('prompt_quiz.html')

def generate_questions_from_prompt_advanced(subject, prompt, num_questions, difficulty, qtype):
    system_prompt = (
        f"Generate {num_questions} {qtype} questions for the subject '{subject}' "
        f"with difficulty '{difficulty}'. Use this prompt/context: {prompt}. "
        "For each question, provide four options (a, b, c, d) and indicate the correct answer. "
        "Return the result as a JSON list of objects with 'question', 'options', and 'answer'."
    )
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": system_prompt}],
            max_tokens=1500,
            temperature=0.7
        )
        import json
        content = response['choices'][0]['message']['content']
        questions = json.loads(content)
        for q in questions:
            q['options'] = [f"({chr(97+i)}) {opt}" for i, opt in enumerate(q['options'])]
        return questions
    except Exception as e:
        sample_options = ['(a) Option 1', '(b) Option 2', '(c) Option 3', '(d) Option 4']
        questions = []
        for i in range(num_questions):
            q_text = f"[{subject}] {prompt} — {difficulty} {qtype} Question {i+1}?"
            answer = "Option 1"
            questions.append({
                'question': q_text,
                'options': sample_options,
                'answer': answer
            })
        return questions

# --- Additional Feature Placeholders ---
@app.route('/create_quiz')
def create_quiz():
    return render_template('feature_placeholder.html', title='Create Quiz', message='This feature will allow you to create custom quizzes. Coming soon!')

@app.route('/practice')
def practice():
    return render_template('feature_placeholder.html', title='Start Practice', message='Practice mode will let you take adaptive quizzes. Coming soon!')

@app.route('/create_gate')
def create_gate():
    return render_template('feature_placeholder.html', title='New GATE Set', message='Generate a new GATE-style question set. Coming soon!')

@app.route('/topic_bank')
def topic_bank():
    return render_template('feature_placeholder.html', title='Topic-wise Bank', message='Browse questions by topic. Coming soon!')

@app.route('/analytics')
def analytics_placeholder():
    return render_template('feature_placeholder.html', title='Performance Analytics', message='Analyze your quiz performance. Coming soon!')

# --- Utility Functions ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def format_quiz_text(questions):
    lines = []
    for i, q in enumerate(questions, 1):
        lines.append(f"Q{i}: {q['question']}")
        for opt in q['options']:
            lines.append(f"    {opt}")
        lines.append(f"Answer: {q['answer']}")
        lines.append("")
    return '\n'.join(lines)

def format_quiz_word(questions):
    doc = Document()
    doc.add_heading('Generated Quiz', 0)
    for i, q in enumerate(questions, 1):
        doc.add_paragraph(f"Q{i}: {q['question']}", style='List Number')
        for opt in q['options']:
            doc.add_paragraph(opt, style='List Bullet')
        doc.add_paragraph(f"Answer: {q['answer']}")
    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf

def format_quiz_pdf(questions):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Arial', 'B', 14)
    pdf.cell(0, 10, 'Generated Quiz', ln=True, align='C')
    pdf.set_font('Arial', '', 12)
    for i, q in enumerate(questions, 1):
        pdf.multi_cell(0, 10, f"Q{i}: {q['question']}")
        for opt in q['options']:
            pdf.cell(0, 8, f"    {opt}", ln=True)
        pdf.cell(0, 8, f"Answer: {q['answer']}", ln=True)
        pdf.ln(2)
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf

# --- Routes ---
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return "No file part", 400
        file = request.files['file']
        if file.filename == '':
            return "No selected file", 400
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            raw_text = extract_text(filepath)
            questions = parse_questions(raw_text)
            quiz_id = len(quizzes) + 1
            quizzes[quiz_id] = {'questions': questions}
            return redirect(url_for('quiz', quiz_id=quiz_id))
    return render_template('index.html')

@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    subject = request.form.get('subject', '').strip()
    syllabus = request.form.get('syllabus', '').strip()
    num_questions = int(request.form.get('num_questions', 10))
    if not subject or not syllabus or num_questions < 1:
        return "Invalid input", 400
    questions = generate_questions_from_prompt(subject, syllabus, num_questions)
    quiz_id = len(quizzes) + 1
    quizzes[quiz_id] = {'questions': questions}
    return redirect(url_for('quiz', quiz_id=quiz_id))


import datetime

@app.route('/quiz/<int:quiz_id>', methods=['GET', 'POST'])
def quiz(quiz_id):
    quiz_data = quizzes.get(quiz_id)
    if not quiz_data:
        return "Quiz not found", 404
    questions = quiz_data['questions']
    if request.method == 'POST':
        user_answers = request.form
        score = 0
        results = []
        for i, question in enumerate(questions):
            correct = question.get('answer')
            user_ans = user_answers.get(f'question_{i}', '').strip()
            is_correct = (user_ans.lower() == correct.lower())
            if is_correct:
                score += 1
            results.append({
                'question': question.get('question'),
                'user_answer': user_ans,
                'correct_answer': correct,
                'is_correct': is_correct
            })
        feedback = "Keep practicing to improve!"  # Replace with AI-driven feedback logic as needed
        # Save to history
        quiz_history.append({
            'quiz_id': quiz_id,
            'score': score,
            'total': len(questions),
            'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'subject': quiz_data.get('subject', ''),
            'prompt': quiz_data.get('prompt', ''),
            'difficulty': quiz_data.get('difficulty', ''),
            'qtype': quiz_data.get('qtype', '')
        })
        return render_template('result.html', score=score, total=len(questions), results=results, feedback=feedback, quiz_id=quiz_id)
    return render_template('quiz.html', questions=questions, quiz_id=quiz_id)
# --- Quiz History & Analytics ---
@app.route('/history')
def history():
    # Show all completed quizzes
    return render_template('history.html', history=quiz_history)

@app.route('/analytics')
def analytics():
    # Simple stats: average score, total quizzes, best score
    if not quiz_history:
        stats = {'total': 0, 'average': 0, 'best': 0}
    else:
        total = len(quiz_history)
        scores = [q['score'] for q in quiz_history]
        best = max(scores)
        average = round(sum(scores) / total, 2)
        stats = {'total': total, 'average': average, 'best': best}
    return render_template('analytics.html', stats=stats)

@app.route('/export_quiz/<int:quiz_id>/<string:fmt>', methods=['GET'])
def export_quiz(quiz_id, fmt):
    quiz_data = quizzes.get(quiz_id)
    if not quiz_data:
        return "Quiz not found", 404
    questions = quiz_data['questions']
    if fmt == 'txt':
        text = format_quiz_text(questions)
        return send_file(BytesIO(text.encode()), mimetype='text/plain', as_attachment=True, download_name=f'quiz_{quiz_id}.txt')
    elif fmt == 'docx':
        buf = format_quiz_word(questions)
        return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document', as_attachment=True, download_name=f'quiz_{quiz_id}.docx')
    elif fmt == 'pdf':
        buf = format_quiz_pdf(questions)
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=f'quiz_{quiz_id}.pdf')
    else:
        return "Invalid format", 400

def generate_questions_from_prompt(subject, syllabus, num_questions):
    prompt = (
        f"Generate {num_questions} multiple-choice questions for the subject '{subject}' "
        f"based on the following syllabus or topic: {syllabus}. "
        "For each question, provide four options (a, b, c, d) and indicate the correct answer. "
        "Return the result as a JSON list of objects with 'question', 'options', and 'answer'."
    )
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7
        )
        import json
        content = response['choices'][0]['message']['content']
        questions = json.loads(content)
        for q in questions:
            q['options'] = [f"({chr(97+i)}) {opt}" for i, opt in enumerate(q['options'])]
        return questions
    except Exception as e:
        sample_options = ['(a) Option 1', '(b) Option 2', '(c) Option 3', '(d) Option 4']
        questions = []
        for i in range(num_questions):
            q_text = f"[{subject}] {syllabus} — Sample Question {i+1}?"
            answer = "Option 1"
            questions.append({
                'question': q_text,
                'options': sample_options,
                'answer': answer
            })
        return questions

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)


from flask import Flask, request, render_template, redirect, url_for


import os
from werkzeug.utils import secure_filename
from ocr_module import extract_text
from nlp_module import parse_questions

import openai
from flask import send_file, jsonify
from io import BytesIO
from docx import Document
from fpdf import FPDF
# In-memory storage for demo quizzes
quizzes = {}

# Utility: Format quiz as plain text
def format_quiz_text(questions):
    lines = []
    for i, q in enumerate(questions, 1):
        lines.append(f"Q{i}: {q['question']}")
        for opt in q['options']:
            lines.append(f"    {opt}")
        lines.append(f"Answer: {q['answer']}")
        lines.append("")
    return '\n'.join(lines)

# Utility: Format quiz as Word
def format_quiz_word(questions):
    doc = Document()
    doc.add_heading('Generated Quiz', 0)
    for i, q in enumerate(questions, 1):
        doc.add_paragraph(f"Q{i}: {q['question']}", style='List Number')
        for opt in q['options']:
            doc.add_paragraph(opt, style='List Bullet')
        doc.add_paragraph(f"Answer: {q['answer']}")
    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf

# Utility: Format quiz as PDF
def format_quiz_pdf(questions):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Arial', 'B', 14)
    pdf.cell(0, 10, 'Generated Quiz', ln=True, align='C')
    pdf.set_font('Arial', '', 12)
    for i, q in enumerate(questions, 1):
        pdf.multi_cell(0, 10, f"Q{i}: {q['question']}")
        for opt in q['options']:
            pdf.cell(0, 8, f"    {opt}", ln=True)
        pdf.cell(0, 8, f"Answer: {q['answer']}", ln=True)
        pdf.ln(2)
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf

# Route: Export quiz
@app.route('/export_quiz/<int:quiz_id>/<string:fmt>', methods=['GET'])
def export_quiz(quiz_id, fmt):
    quiz_data = quizzes.get(quiz_id)
    if not quiz_data:
        return "Quiz not found", 404
    questions = quiz_data['questions']
    if fmt == 'txt':
        text = format_quiz_text(questions)
        return send_file(BytesIO(text.encode()), mimetype='text/plain', as_attachment=True, download_name=f'quiz_{quiz_id}.txt')
    elif fmt == 'docx':
        buf = format_quiz_word(questions)
        return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document', as_attachment=True, download_name=f'quiz_{quiz_id}.docx')
    elif fmt == 'pdf':
        buf = format_quiz_pdf(questions)
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=f'quiz_{quiz_id}.pdf')
    else:
        return "Invalid format", 400

# Set your OpenAI API key here (or use environment variable)
openai.api_key = os.getenv('OPENAI_API_KEY', 'your_openai_api_key_here')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}

# In-memory storage for demo quizzes
quizzes = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return "No file part", 400
        file = request.files['file']
        if file.filename == '':
            return "No selected file", 400
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            raw_text = extract_text(filepath)
            questions = parse_questions(raw_text)
            # Save the quiz in memory (or to a database)
            quiz_id = len(quizzes) + 1
            quizzes[quiz_id] = {'questions': questions}
            return redirect(url_for('quiz', quiz_id=quiz_id))
    return render_template('index.html')

# New route: Generate quiz from subject/syllabus/prompt
@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    subject = request.form.get('subject', '').strip()
    syllabus = request.form.get('syllabus', '').strip()
    num_questions = int(request.form.get('num_questions', 10))
    if not subject or not syllabus or num_questions < 1:
        return "Invalid input", 400
    # Generate questions using AI or a mock function
    questions = generate_questions_from_prompt(subject, syllabus, num_questions)
    quiz_id = len(quizzes) + 1
    quizzes[quiz_id] = {'questions': questions}
    return redirect(url_for('quiz', quiz_id=quiz_id))


def generate_questions_from_prompt(subject, syllabus, num_questions):
    prompt = (
        f"Generate {num_questions} multiple-choice questions for the subject '{subject}' "
        f"based on the following syllabus or topic: {syllabus}. "
        "For each question, provide four options (a, b, c, d) and indicate the correct answer. "
        "Return the result as a JSON list of objects with 'question', 'options', and 'answer'."
    )
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7
        )
        import json
        # Try to parse the response as JSON
        content = response['choices'][0]['message']['content']
        questions = json.loads(content)
        # Ensure options are formatted as (a), (b), (c), (d)
        for q in questions:
            q['options'] = [f"({chr(97+i)}) {opt}" for i, opt in enumerate(q['options'])]
        return questions
    except Exception as e:
        # Fallback to mock questions if OpenAI fails
        sample_options = ['(a) Option 1', '(b) Option 2', '(c) Option 3', '(d) Option 4']
        questions = []
        for i in range(num_questions):
            q_text = f"[{subject}] {syllabus} — Sample Question {i+1}?"
            answer = "Option 1"
            questions.append({
                'question': q_text,
                'options': sample_options,
                'answer': answer
            })
        return questions

@app.route('/quiz/<int:quiz_id>', methods=['GET', 'POST'])
def quiz(quiz_id):
    quiz_data = quizzes.get(quiz_id)
    if not quiz_data:
        return "Quiz not found", 404
    questions = quiz_data['questions']
    if request.method == 'POST':
        # Evaluate answers and show results
        user_answers = request.form
        score = 0
        results = []
        for i, question in enumerate(questions):
            correct = question.get('answer')
            user_ans = user_answers.get(f'question_{i}', '').strip()
            is_correct = (user_ans.lower() == correct.lower())
            if is_correct:
                score += 1
            results.append({
                'question': question.get('question'),
                'user_answer': user_ans,
                'correct_answer': correct,
                'is_correct': is_correct
            })
        feedback = "Keep practicing to improve!"  # Replace with AI-driven feedback logic as needed
        return render_template('result.html', score=score, total=len(questions), results=results, feedback=feedback)
    return render_template('quiz.html', questions=questions, quiz_id=quiz_id)

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
