from unittest import TestCase

from pathspec.util import normalize_file


class NormalizeFileTest(TestCase):
	def test_repeated_current_directory_prefixes(self):
		for file in ('./a.txt', '././a.txt', './././a.txt', '/././a.txt'):
			with self.subTest(file=file):
				self.assertEqual(normalize_file(file), 'a.txt')

	def test_preserve_other_dotted_paths(self):
		for file in ('.hidden', '../a.txt', '.../a.txt', 'dir/../a.txt'):
			with self.subTest(file=file):
				self.assertEqual(normalize_file(file), file)
