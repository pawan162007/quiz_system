# import re

# def parse_questions(text):
#     questions = []
#     lines = text.split('\n')
#     current_question = None
#     for line in lines:
#         line = line.strip()
#         if not line:
#             continue
#         # Start a new question if the line ends with a question mark
#         if line.endswith('?'):
#             if current_question:
#                 questions.append(current_question)
#             current_question = {'question': line, 'options': [], 'answer': ''}
#         # Look for options that begin with A), B), C), or D)
#         elif re.match(r'^[A-D]\)', line):
#             if current_question:
#                 current_question['options'].append(line)
#                 # For demo purposes, assume the first option is the correct answer
#                 if not current_question['answer']:
#                     parts = line.split(')', 1)
#                     if len(parts) > 1:
#                         current_question['answer'] = parts[1].strip()
#         else:
#             # Append additional text to the current question if it exists
#             if current_question:
#                 current_question['question'] += ' ' + line
#     if current_question:
#         questions.append(current_question)
#     return questions

import re

def split_questions(raw_text):
    # Remove extraneous administrative text (this regex is an example; adjust based on your data)
    cleaned_text = re.sub(r'(Head office|Branch office|Phone:|Website:|Email:).*', '', raw_text, flags=re.DOTALL)
    # Split the text into parts using a pattern like "number + period"
    parts = re.split(r'\n?\d+\.\s', cleaned_text)
    # Remove any empty strings from the result
    questions = [part.strip() for part in parts if part.strip()]
    return questions

def parse_questions(text):
    question_list = []
    # First, split the text into separate questions.
    raw_questions = split_questions(text)
    for raw_q in raw_questions:
        # For each raw question, attempt to extract the question statement and the options.
        # Example: Split on patterns like " (a)" to start the options.
        question_split = re.split(r'\s+\(a\)', raw_q)
        if len(question_split) > 1:
            question_text = question_split[0].strip()
            options_text = "(a)" + question_split[1]
            # Split options based on common option markers (a), (b), (c), etc.)
            options = re.split(r'\s+\([b-d]\)', options_text)
            # We may need to re-add the markers for clarity.
            # For demo purposes, assume the first option is correct.
            answer = options[0].replace('(a)', '').strip()
            question_list.append({
                'question': question_text,
                'options': options,  # In practice, you might want to reformat these options
                'answer': answer
            })
        else:
            # If no options pattern is found, store the raw question text
            question_list.append({
                'question': raw_q,
                'options': [],
                'answer': ''
            })
    return question_list
