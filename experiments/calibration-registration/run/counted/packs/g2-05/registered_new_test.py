from unittest import TestCase

import pathspec
from pathspec.util import normalize_file


class NormalizeFileTest(TestCase):
	def test_current_directory_prefix_with_custom_separator(self):
		self.assertEqual(normalize_file('.\\.\\a.txt', separators=('\\',)), 'a.txt')

	def test_repeated_prefixes_with_anchored_patterns(self):
		for spec_class in (pathspec.PathSpec, pathspec.GitIgnoreSpec):
			with self.subTest(spec_class=spec_class):
				spec = spec_class.from_lines('gitignore', ['/build/'], backend='simple')
				file = '././build/output.txt'
				self.assertTrue(spec.match_file(file))
				self.assertEqual(list(spec.match_files([file])), [file])
