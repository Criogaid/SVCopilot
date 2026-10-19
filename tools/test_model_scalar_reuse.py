"""Negative controls for the bounded scalar-owner applicability comparison."""
from pathlib import Path
import tempfile
import unittest

from verify_model_scalars import ROOT,model_setter_owner_tokens
from verify_parent_navigation import pointer_owner_tokens
from verify_session_abi_evidence import session_discard_tokens
from verify_attribute_input_admission import fixed_input_tokens


class ModelOwnerReuseTests(unittest.TestCase):
    def setUp(self):
        self.source=(ROOT/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8')
        self.folder=tempfile.TemporaryDirectory(prefix='sv2-owner-reuse-')
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'owner.cpp'
        self.reference=model_setter_owner_tokens(ROOT/'sdk/backend/live/sv_scalar_setters.cpp')

    def changed(self,needle,replacement):
        self.assertEqual(self.source.count(needle),1)
        self.path.write_text(self.source.replace(needle,replacement),encoding='utf-8')

    def test_reachable_statement_next_to_dormant_guard_is_preserved(self):
        self.changed('if (playback_seek) {','call.status = SV_ERR_INTERNAL;\n    if (playback_seek) {')
        self.assertNotEqual(model_setter_owner_tokens(self.path),self.reference)

    def test_changed_receiver_discriminator_is_rejected(self):
        self.changed('const bool playback_seek = type == SV_TD_PLAYBACK',
                     'const bool playback_seek = type == SV_TD_TRACK')
        with self.assertRaises(ValueError):model_setter_owner_tokens(self.path)

    def test_playback_body_is_dormant_for_fixed_model_receivers(self):
        self.changed('call.status = playback_seek_ready(object, call.values, call.count);',
                     'call.status = SV_ERR_INTERNAL;')
        self.assertEqual(model_setter_owner_tokens(self.path),self.reference)


class NavigationOwnerReuseTests(unittest.TestCase):
    def setUp(self):
        self.source=(ROOT/'sdk/backend/live/sv_access.c').read_text(encoding='utf-8')
        self.folder=tempfile.TemporaryDirectory(prefix='sv2-nav-reuse-')
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'nav.c'
        self.reference=pointer_owner_tokens(ROOT/'sdk/backend/live/sv_access.c')

    def changed(self,needle,replacement):
        self.assertEqual(self.source.count(needle),1)
        self.path.write_text(self.source.replace(needle,replacement),encoding='utf-8')

    def test_model_statement_next_to_editor_arm_is_preserved(self):
        needle='    } else if (read->operation == NAV_EDITOR_TRACK'
        self.changed(needle,'        child = NULL;\n'+needle)
        self.assertNotEqual(pointer_owner_tokens(self.path),self.reference)

    def test_editor_discriminator_change_is_rejected(self):
        self.changed('read->operation == NAV_EDITOR_TRACK || read->operation == NAV_EDITOR_REF',
                     'read->operation == NAV_TRACK || read->operation == NAV_EDITOR_REF')
        self.assertNotEqual(pointer_owner_tokens(self.path),self.reference)

    def test_editor_body_is_unreachable_for_fixed_model_operations(self):
        self.changed('bool track = read->operation == NAV_EDITOR_TRACK;', 'bool track = false;')
        self.assertEqual(pointer_owner_tokens(self.path),self.reference)


class SessionOwnerReuseTests(unittest.TestCase):
    def setUp(self):
        self.source=(ROOT/'sdk/backend/live/sv_cores.c').read_text(encoding='utf-8')
        self.folder=tempfile.TemporaryDirectory(prefix='sv2-session-reuse-')
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'session.c'
        self.reference=session_discard_tokens(ROOT/'sdk/backend/live/sv_cores.c')

    def test_changed_cleanup_guard_is_not_ignored(self):
        needle='if (owned_cleanup != SV_OK) return owned_cleanup;'
        self.assertEqual(self.source.count(needle),1)
        self.path.write_text(self.source.replace(needle,'if (owned_cleanup == SV_OK) return owned_cleanup;'),encoding='utf-8')
        self.assertNotEqual(session_discard_tokens(self.path),self.reference)

    def test_adjacent_reachable_disposal_statement_is_preserved(self):
        needle='if (owned_cleanup != SV_OK) return owned_cleanup;'
        self.path.write_text(self.source.replace(needle,needle+'\n    g_sessionEnv = NULL;'),encoding='utf-8')
        self.assertNotEqual(session_discard_tokens(self.path),self.reference)


class DictionaryOwnerReuseTests(unittest.TestCase):
    def setUp(self):
        self.source=(ROOT/'adapter/tests/probe_attribute_write.h').read_text(encoding='utf-8')
        self.folder=tempfile.TemporaryDirectory(prefix='sv2-input-reuse-')
        self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'input.h'
        self.reference=fixed_input_tokens(ROOT/'adapter/tests/probe_attribute_write.h')

    def test_changed_fixed_arity_is_rejected(self):
        needle='sv_thunk_arity_is_exact(entry,1)'
        self.assertEqual(self.source.count(needle),1)
        self.path.write_text(self.source.replace(needle,'sv_thunk_arity_is_exact(entry,0)'),encoding='utf-8')
        self.assertNotEqual(fixed_input_tokens(self.path),self.reference)

    def test_adjacent_reachable_statement_is_preserved(self):
        needle='if(!sv_thunk_arity_is_exact(entry,1))'
        self.path.write_text(self.source.replace(needle,'c->status=SV_ERR_INTERNAL;\n    '+needle),encoding='utf-8')
        self.assertNotEqual(fixed_input_tokens(self.path),self.reference)


if __name__=='__main__':unittest.main()
