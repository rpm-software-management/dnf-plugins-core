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

import tests.support as support
import versionlock


class ExcludedPackageTest(support.TestCase):
    """Tell a package that is excluded apart from one that is not there.

    Both end up matching nothing, so without the second lookup they produce
    the same "No package found" message and send the user hunting for a
    package that is in fact present.
    """

    def _message(self, present_when_excludes_ignored):
        """Run _write_locklist for a spec that matches nothing, return stdout.

        _write_locklist asks the sack twice when the first query is empty:
        once normally, then once with the excludes ignored. Only the second
        answer differs between the two cases under test.
        """
        matched = [mock.Mock()] if present_when_excludes_ignored else []
        with mock.patch.object(versionlock.dnf.subject, 'Subject') as subject:
            subject.return_value.get_best_query.side_effect = [[], matched]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                versionlock._write_locklist(mock.Mock(), ['pkg'], False,
                                            False, '', 'info', '')
        return out.getvalue().strip()

    def test_excluded_package_is_reported_as_excluded(self):
        self.assertEqual(self._message(True),
                         '%s pkg' % versionlock.EXCLUDED_SPEC)

    def test_absent_package_is_still_reported_as_not_found(self):
        self.assertEqual(self._message(False),
                         '%s pkg' % versionlock.NOTFOUND_SPEC)
