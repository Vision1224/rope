import unittest
from textwrap import dedent

from rope.base import exceptions
from rope.refactor import move
from rope.refactor.rename import Rename
from ropetest import testutils


class MoveOntoExistingResourceTest(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.project = testutils.sample_project()

    def tearDown(self):
        testutils.remove_project(self.project)
        super().tearDown()

    def _write(self, name, source, folder=None):
        module = testutils.create_module(self.project, name, folder)
        module.write(source)
        return module

    def test_rename_module_onto_existing_module(self):
        mod = self._write("mod", "a_var = 1\n")
        other = self._write("other", "keep = 2\n")
        user = self._write("user", "import mod\nprint(mod.a_var)\n")

        with self.assertRaises(exceptions.RefactoringError):
            Rename(self.project, mod).get_changes("other")

        self.assertEqual("a_var = 1\n", mod.read())
        self.assertEqual("keep = 2\n", other.read())
        self.assertEqual("import mod\nprint(mod.a_var)\n", user.read())

    def test_rename_package_onto_existing_folder(self):
        pkg = testutils.create_package(self.project, "pkg")
        testutils.create_package(self.project, "other")

        with self.assertRaises(exceptions.RefactoringError):
            Rename(self.project, pkg).get_changes("other")

        self.assertTrue(pkg.exists())
        self.assertFalse(self.project.root.has_child("other/pkg"))

    def test_move_module_into_package_that_has_the_same_module(self):
        mod = self._write("mod", "a_var = 1\n")
        pkg = testutils.create_package(self.project, "pkg")
        other = self._write("mod", "keep = 2\n", pkg)
        user = self._write(
            "user",
            dedent("""\
                import mod
                print(mod.a_var)
            """),
        )
        before = user.read()

        with self.assertRaises(exceptions.RefactoringError):
            move.create_move(self.project, mod).get_changes(pkg)

        self.assertEqual("a_var = 1\n", mod.read())
        self.assertEqual("keep = 2\n", other.read())
        self.assertEqual(before, user.read())

    def test_rename_module_onto_existing_package(self):
        mod = self._write("mod", "a_var = 1\n")
        testutils.create_package(self.project, "other")

        with self.assertRaises(exceptions.RefactoringError):
            Rename(self.project, mod).get_changes("other")

    def test_rename_package_onto_existing_module(self):
        pkg = testutils.create_package(self.project, "pkg")
        self._write("other", "keep = 2\n")

        with self.assertRaises(exceptions.RefactoringError):
            Rename(self.project, pkg).get_changes("other")

    def test_move_module_into_package_that_has_the_same_package(self):
        mod = self._write("mod", "a_var = 1\n")
        pkg = testutils.create_package(self.project, "pkg")
        testutils.create_package(self.project, "mod", pkg)

        with self.assertRaises(exceptions.RefactoringError):
            move.create_move(self.project, mod).get_changes(pkg)

    def test_move_package_into_package_that_has_the_same_module(self):
        mod = testutils.create_package(self.project, "mod")
        pkg = testutils.create_package(self.project, "pkg")
        self._write("mod", "keep = 2\n", pkg)

        with self.assertRaises(exceptions.RefactoringError):
            move.create_move(self.project, mod).get_changes(pkg)

    def test_rename_module_next_to_a_folder_that_is_not_a_package(self):
        mod = self._write("mod", "a_var = 1\n")
        self.project.root.create_folder("data")

        self.project.do(Rename(self.project, mod).get_changes("data"))

        self.assertEqual("a_var = 1\n", self.project.get_file("data.py").read())

    def test_undo_and_redo_of_a_module_rename(self):
        mod = self._write("mod", "a_var = 1\n")

        self.project.do(Rename(self.project, mod).get_changes("renamed"))
        self.project.history.undo()
        self.project.history.redo()

        self.assertEqual("a_var = 1\n", self.project.get_file("renamed.py").read())
        self.assertFalse(mod.exists())
