import re
import fitz
import logging

keywords = {
    'golomt': ['Хэвлэсэн огноо','FIVUSR','Данс','Харилцагчийн нэр','IBAN','Хамрах хугацаа'],
    'khan': ['Интервал','Хэрэглэгч','Дансны дугаар','Printed Date'],
    'khan2': ['Харилцагчийн нэр','Хамтран эзэмшигч','Дансны төрөл','Дансны дугаар','IBAN no','Валютын төрөл','Салбар','www.khanbank.com'],
    'khan3': ['Харилцагчийн нэр:', 'Интервал:', 'Дансны дугаар:', 'IBAN no:'],
    'tdb': ['Харилцагч','Дансны дугаар','Эхний үлдэгдэл','Эцсийн үлдэгдэл','Битүүмж','Боломжит үлдэгдэл','Хэвлэсэн огноо','Хамрах хугацаа'],
    'sbm': ['Харилцагч','Дансны нэр','Дансны дугаар','Хамрах хугацаа','Хэвлэсэн огноо'],
    'xac1': ['Үндсэн эзэмшигч','Хамтран эзэмшигч','Дансны дугаар','Бүтээгдэхүүн','Валют','Нийт орлого','Нийт зарлага','Эхлэх өдөр','Дуусах огноо'],
    'xac2': ['Дансны дугаар','Валютын төрөл','Данс эзэмшигчийн нэр','Эхлэсэн огноо','Дууссан огноо'],
    'arig2': ['Данс эзэмшигч','Данс','Дансны төрөл','Эхлэх огноо','Дуусах огноо'],
    'bogd2': ['Компани','Харилцагч','Дансны нэр','Дансны дугаар','Хамрах хугацаа','Хэвлэсэн огноо','Эхний үлдэгдэл'],
    'mbank': ['Хэвлэсэн огноо','Дансны дугаар','Дансны эзэмшигчийн нэр','Хамрах хугацаа'],
    'capitron': ['Дансны нэр','Дансны дугаар','Мөнгөний нэгж','Эхлэх огноо','Дуусах огноо','Эхний үлдэгдэл']
}

def extract_first_page_text(file_path):
    doc = fitz.open(file_path)
    first_page = doc[0]
    page_height = first_page.rect.height
    top_third_height = page_height / 3
    top_third_rect = fitz.Rect(0, 0, first_page.rect.width, top_third_height)
    top_third_text = first_page.get_text("text", clip=top_third_rect)
    return top_third_text

def identify_category(text):
    for category, words in keywords.items():
        if all(word in text for word in words):
            return category
    return 'unknown'

def categorize_bank(file_path):
    text = extract_first_page_text(file_path)
    category = identify_category(text)
    return category

# Example usage
file_path = '/content/drive/MyDrive/Colab Notebooks/cars/statement/logo_tanik/all_types_huulga/mbank_baiguullaga.pdf'
category = categorize_bank(file_path)
logging.error("Bank Category:", category)
