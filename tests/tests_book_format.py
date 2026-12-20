import unittest
import zipfile

from services.book_format import chose_format, read_txt, read_epub_file, read_fb2
from unittest.mock import patch, mock_open, MagicMock
import xml.etree.ElementTree as ET

class TestChoseFormat(unittest.TestCase):
    @patch('services.book_format.read_txt')
    def test_read_txt(self, mock_read_txt):
        chose_format('books/заметки.txt')
        mock_read_txt.assert_called_once_with('books/заметки.txt')

    @patch('services.book_format.read_epub_file')
    def test_read_epub(self, mock_read_epub):
        chose_format('books/заметки.epub')
        mock_read_epub.assert_called_once_with('books/заметки.epub')

    @patch('services.book_format.read_fb2')
    def test_read_fb2(self, mock_read_fb2):
        chose_format('books/заметки.fb2')
        mock_read_fb2.assert_called_once_with('books/заметки.fb2')


    @patch('services.book_format.read_fb2')
    def test_read_fb2_zip(self, mock_read_zip):
        chose_format('books/заметки.fb2.zip')
        mock_read_zip.assert_called_once_with('books/заметки.fb2.zip')

    @patch(
        'services.book_format.LEXICON',
        new={'wrong_format': 'загружен файл неверного формата...'}
    )
    def test_wrong_format(self):
        func = chose_format('books/заметки.doc')
        self.assertEqual(func, 'загружен файл неверного формата...')


class TestReadTxt(unittest.TestCase):
    def setUp(self):
        patcher = patch('services.book_format.open', new_callable=mock_open)
        self.mock_txt = patcher.start()
        self.addCleanup(patcher.stop)

    def test_open_correct_file(self):
        self.mock_txt.return_value.read.return_value = 'Текст книги'
        read_txt('books/заметки.txt')
        self.mock_txt.assert_called_with('books/заметки.txt', 'r', encoding='utf-8')
        self.assertEqual(read_txt('books/заметки.txt'), 'Текст книги')

    @patch('services.book_format.LEXICON',
        new={'error': 'Я не могу открыть этот документ, попробуйте загрузить другой.'})
    def test_txt_exception(self):
        self.mock_txt.side_effect = [FileNotFoundError, PermissionError, OSError]
        for _ in range(3):
            self.assertEqual(read_txt('books/заметки.txt'), 'Я не могу открыть этот документ, попробуйте загрузить другой.')

    @patch('services.book_format.LEXICON',
        new={ "empty" : "Этот файл пуст, попробуйте загрузить другой файл"})
    def test_open_empty_file(self):
        self.mock_txt.return_value.read.return_value = ''
        self.assertEqual(read_txt('books/заметки.txt'), "Этот файл пуст, попробуйте загрузить другой файл")


class TestReadEpub(unittest.TestCase):
    def setUp(self):
        patcher = patch('services.book_format.epub.read_epub')
        self.mock_epub = patcher.start()
        self.addCleanup(patcher.stop)

    def test_open_file(self):
        book = MagicMock()
        item = MagicMock()
        book.get_items_of_type.return_value = [item]
        item.get_content.return_value = '<p>Текст книги</p>'
        self.mock_epub.return_value = book
        func = read_epub_file('books/заметки.epub')
        self.assertEqual(func, "Текст книги")

    @patch('services.book_format.LEXICON', new={'empty':"Этот файл пуст, попробуйте загрузить другой файл"})
    def test_epub_empty_file(self):
        self.mock_epub.return_value= []
        func = read_epub_file('books/заметки.epub')
        self.assertEqual(func, 'Этот файл пуст, попробуйте загрузить другой файл')
        self.mock_epub.assert_called_once_with('books/заметки.epub')

    @patch('services.book_format.LEXICON', new={'error': 'Я не могу открыть этот документ, попробуйте загрузить другой.'})
    def test_epub_exception(self):
        self.mock_epub.side_effect = [FileNotFoundError, zipfile.BadZipFile, RuntimeError]
        for _ in range(3):
            self.assertEqual(read_epub_file('books/заметки.epub'), 'Я не могу открыть этот документ, попробуйте загрузить другой.')

class TestReadFb2(unittest.TestCase):
    def setUp(self):
        patcher1 = patch('services.book_format.LEXICON', new={'error': 'Я не могу открыть этот документ, попробуйте загрузить другой.'})

        self.mock_lexicon = patcher1.start()

        self.addCleanup(patcher1.stop)


    def test_zip_correct(self):
        func = read_fb2('test_book_fb2.zip')
        self.assertIsInstance(func, str)
        self.assertIn('Маленькая тестовая книга', func)
        self.assertTrue(zipfile.is_zipfile('test_book_fb2.zip'))

    def test_fb2_correct(self):
        func = read_fb2('test_book.fb2')
        self.assertIsInstance(func, str)
        self.assertIn('Маленькая тестовая книга', func)
        self.assertFalse(zipfile.is_zipfile('test_book.fb2'))



    @patch('services.book_format.zipfile.is_zipfile')
    def test_exception_is_zip(self, mock_is_zip):
        exceptions = [ FileNotFoundError, PermissionError]
        for exception in exceptions:
            with self.subTest(exception=exception):
                mock_is_zip.side_effect = exception
                self.assertEqual(read_fb2('test_book_fb2.zip'),
                                 'Я не могу открыть этот документ, попробуйте загрузить другой.')
        mock_is_zip.assert_called_with('test_book_fb2.zip')

    @patch('services.book_format.zipfile.ZipFile')
    def test_exception_zipfile(self, mock_zipfile):
        exceptions = [zipfile.BadZipFile, FileNotFoundError, PermissionError, OSError]
        for exception in exceptions:
            with self.subTest(exception=exception):
                mock_zipfile.side_effect = exception
                self.assertEqual(read_fb2('test_book_fb2.zip'),
                                 'Я не могу открыть этот документ, попробуйте загрузить другой.')
        mock_zipfile.assert_called_with('test_book_fb2.zip', 'r')


    @patch('services.book_format.zipfile.ZipFile.open')
    def test_exception_z_open(self, mock_z_open):
        exceptions = [zipfile.BadZipFile, KeyError, OSError, NotImplementedError]
        for exception in exceptions:
            with self.subTest(exception=exception):
                mock_z_open.side_effect = exception
                self.assertEqual(read_fb2('test_book_fb2.zip'), 'Я не могу открыть этот документ, попробуйте загрузить другой.')
        mock_z_open.assert_called_with('book.fb2')


    @patch('services.book_format.ET.parse')
    def test_exception_parse_zip(self, mock_parse):
        exceptions = [ValueError, OSError, ET.ParseError]
        for exception in exceptions:
            with self.subTest(exception=exception):
                mock_parse.side_effect = exception
                self.assertEqual(read_fb2('test_book_fb2.zip'), 'Я не могу открыть этот документ, попробуйте загрузить другой.')
        self.assertTrue(mock_parse.called)

    @patch('services.book_format.ET.parse')
    def test_exception_parse_fb2(self, mock_parse):
        exceptions = [ValueError, OSError, ET.ParseError]
        for exception in exceptions:
            with self.subTest(exception=exception):
                mock_parse.side_effect = exception
                self.assertEqual(read_fb2('test_book.fb2'),
                                 'Я не могу открыть этот документ, попробуйте загрузить другой.')
        mock_parse.assert_called_with('test_book.fb2')
