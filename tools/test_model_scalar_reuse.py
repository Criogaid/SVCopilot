"""Negative controls for the bounded scalar-owner applicability comparison."""
from pathlib import Path
import tempfile
import unittest

from verify_model_scalars import ROOT,model_setter_owner_tokens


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


if __name__=='__main__':unittest.main()
