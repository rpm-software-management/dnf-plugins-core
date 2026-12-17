# Copyright (C) 2026 Red Hat, Inc.
#
# This copyrighted material is made available to anyone wishing to use,
# modify, copy, or redistribute it subject to the terms and conditions of
# the GNU General Public License v.2, or (at your option) any later version.
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY expressed or implied, including the implied warranties of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General
# Public License for more details.  You should have received a copy of the
# GNU General Public License along with this program; if not, write to the
# Free Software Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
# 02110-1301, USA.  Any Red Hat trademarks that are incorporated in the
# source code or documentation are not subject to the GNU General Public
# License and may only be used or replicated with the express permission of
# Red Hat, Inc.
#

from __future__ import absolute_import
from __future__ import unicode_literals
from tests.support import mock

import contextlib
import io
import os
import tempfile

import tests.support as support
import versionlock

LOCKED = 'python3-dnf-0:4.14.0-1.noarch.*'
OTHER = 'python3-rpm-0:4.16.1-3.noarch.*'


class SearchLocklistTest(support.TestCase):
    """Resolution of the arguments of 'versionlock add' and 'exclude'."""

    def _search(self, locklist, packages):
        with mock.patch.object(versionlock, '_read_locklist',
                               return_value=locklist):
            return versionlock._search_locklist(packages)

    def test_unmatched_argument_is_offered_for_resolution(self):
        self.assertEqual(self._search([], ['python3-*']),
                         [('python3-*', '')])

    def test_matching_lock_does_not_stop_resolution(self):
        # A pattern can cover both locked and unlocked packages.  The locked
        # one has to be reported, but the pattern still needs resolving so
        # that the packages it matches which are not locked yet get locked.
        self.assertEqual(self._search([LOCKED], ['python3-*']),
                         [(LOCKED, 'add'), ('python3-*', '')])

    def test_matching_exclude_is_reported_as_exclude(self):
        self.assertEqual(self._search(['!' + LOCKED], ['python3-*']),
                         [('!' + LOCKED, 'exclude'), ('python3-*', '')])

    def test_every_matching_entry_is_reported(self):
        self.assertEqual(self._search([LOCKED, OTHER], ['python3-*']),
                         [(LOCKED, 'add'), (OTHER, 'add'), ('python3-*', '')])

    def test_each_argument_is_handled_separately(self):
        self.assertEqual(self._search([LOCKED], ['python3-dnf', 'vim']),
                         [(LOCKED, 'add'), ('python3-dnf', ''), ('vim', '')])


class WriteLocklistTest(support.TestCase):
    """Entries already present must not be written a second time."""

    def setUp(self):
        handle, self.locklist_fn = tempfile.mkstemp(suffix='.versionlock')
        os.close(handle)
        patcher = mock.patch.object(versionlock, 'locklist_fn',
                                    self.locklist_fn)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(os.unlink, self.locklist_fn)

    def _write(self, specs, exclude=False):
        # raw=True keeps the specs as given, so no package sack is needed.
        with contextlib.redirect_stdout(io.StringIO()):
            versionlock._write_locklist(None, specs, True, False, '', 'info',
                                        exclude)
        with open(self.locklist_fn) as fobj:
            return [line.strip() for line in fobj if line.strip()]

    def test_new_specs_are_written(self):
        self.assertEqual(sorted(self._write([LOCKED, OTHER])),
                         sorted([LOCKED, OTHER]))

    def test_already_locked_specs_are_skipped(self):
        self._write([LOCKED])
        self.assertEqual(self._write([LOCKED, OTHER]), [LOCKED, OTHER])

    def test_already_excluded_specs_are_skipped(self):
        self._write([LOCKED], exclude=True)
        self.assertEqual(self._write([LOCKED, OTHER], exclude=True),
                         ['!' + LOCKED, '!' + OTHER])

    def test_an_exclude_does_not_hide_a_missing_lock(self):
        # '!spec' and 'spec' are different entries; neither may mask the
        # other when deciding what still has to be written.
        self._write([LOCKED], exclude=True)
        self.assertEqual(self._write([LOCKED]), ['!' + LOCKED, LOCKED])
