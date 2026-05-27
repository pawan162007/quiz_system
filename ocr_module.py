import cv2
import pytesseract

# If Tesseract is not in your PATH, uncomment and set the path below:
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text(image_path):
    # Read the image using OpenCV
    img = cv2.imread(image_path)
    # Convert the image to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Apply thresholding to binarize the image (improves OCR accuracy)
    thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    # Apply median blur to reduce noise
    processed = cv2.medianBlur(thresh, 3)
    # Extract text from the processed image using pytesseract
    text = pytesseract.image_to_string(processed)
    return text
