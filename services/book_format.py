import xml.etree.ElementTree as ET
import zipfile
from bdb import Breakpoint

import ebooklib
from bs4 import BeautifulSoup
from ebooklib import epub
import re
import logging
from  lexicon.lexicon import LEXICON

logger = logging.getLogger(__name__)

def chose_format(file_path):
    file_path = file_path.lower()
    if file_path.endswith('.txt'):
        return read_txt(file_path)
    elif file_path.endswith('.zip' ) or file_path.endswith('.fb2' ):
        return read_fb2(file_path)
    elif file_path.endswith('.epub'):
        return read_epub_file(file_path)
    else:
        logger.warning('Не поддерживаемый формат')
        return f'{LEXICON["wrong_format"]}'


def read_fb2(file_path):
    # Эта функция читает файл .fb2(.zip) и возвращает строку
    try:
    # Проверяем, является ли файл ZIP-архивом (.fb2.zip или переименованный .fb2)
        if zipfile.is_zipfile(file_path):

            with zipfile.ZipFile(file_path, 'r') as z:
                # Берем первый попавшийся xml/fb2 файл из архива
                namelist = z.namelist()

                file_fb2 = None
                for file in namelist:
                    if file.lower().endswith('.fb2'):
                        file_fb2 = file
                        break

                with z.open(file_fb2) as f:
                    tree = ET.parse(f)
        else:

            tree = ET.parse(file_path)
        root = tree.getroot()

      # Пространство имен FB2 (обычно xmlns="http://gribuser.ru")
      # Извлекаем namespace динамически, если он есть
        ns = ''
        if root.tag.startswith('{'):
            ns = root.tag.split('}')[0] + '}'

      # Находим все теги <p> (параграфы) внутри тела книги <body>
        body = root.find(f'.//{ns}body')
        if body is None:
            body = root

        paragraphs = []
        for elem in body.iter(f'{ns}p'):
            if elem.text:
                paragraphs.append(elem.text)

        return '\n'.join(paragraphs)

    except zipfile.BadZipFile :
        logger.error('Damaged ZIP archive.')
        return LEXICON['error']

    except ET.ParseError:
        logger.error('Invalid FB2 XML')
        return LEXICON['error']

    except Exception :
        logger.error(f'Unexpected error while reading FB2')
        return LEXICON['error']

def read_txt(file_path):
    # Эта функция читает файл .txt и возвращает строку
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            if content:
                return content
            else:
                logger.warning('File is empted')
                return f'{LEXICON['empty']}'
    except Exception:
        logger.error('Unexpected error while reading TXT')
        return LEXICON['error']

def read_epub_file(file_path):
    try:
        book = epub.read_epub(file_path)
        text_content = []

        if book:
            for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
                content = item.get_content()
                # Парсим HTML с помощью BeautifulSoup, чтобы убрать теги
                soup = BeautifulSoup(content, 'html.parser')
                for tag in soup.find_all(["p", "h1", "h2", "h3"]):
                    text = tag.get_text(separator="", strip=False)
                    # Убираем лишние пробелы и переносы внутри абзаца
                    text = re.sub(r"\s+", " ", text).strip()
                    if text:
                        text_content.append(text)

            return '\n'.join(text_content)
        else:
            logger.warning('File is empted')
            return f'{LEXICON['empty']}'
    except Exception:
        logger.error('Unexpected error while reading EPUB')
        return LEXICON['error']

