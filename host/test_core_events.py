"""Compiler-free checks for generated native event capture; no engine is loaded."""
import re
import unittest
from pathlib import Path

from host.gen_stubs import event_capture, event_method, event_parameters, methods


class CoreEventsTests(unittest.TestCase):
    def test_getters_do_not_become_events(self):
        for name, result in [('isDirty', 'bool'), ('GetHeadSelectedUnit', 'ICvUnit1*'), ('canEndTurn', 'bool'),
                             ('Destroy', 'void'), ('QueryInterface', 'void*')]:
            self.assertFalse(event_method('ui', name, result))
        self.assertFalse(event_method('engine', 'GetGameCoreLock', 'void'))
        for name, result in [('setDirty', 'void'), ('PublishActivePlayerTurnStart', 'void'),
                             ('AddMessage', 'uint'), ('RemoveFromSelectionList', 'bool')]:
            self.assertTrue(event_method('ui', name, result))
        self.assertTrue(event_method('engine', 'GameplayUnitCombat', 'uint'))

    def test_capture_precedes_original_policy_and_does_not_replace_it(self):
        source = '''class Example {
virtual void AddNotification(int id, const char* text, bool visible) = 0;
virtual void AddPopup(const CvPopupInfo& popup) = 0;
virtual bool isDirty(int bit) = 0;
};'''
        generated = list(methods(source, 'Example', 'ui', {'ui.AddNotification': 'retained'}))
        self.assertIn('engineNoop("ui.AddNotification")', generated[0])
        self.assertIn('engineUnsupported("ui.AddPopup")', generated[1])
        self.assertLess(generated[0].index('cl3_event.emit()'), generated[0].index('engineNoop('))
        self.assertIn('cl3events::string(text)', generated[0])
        self.assertIn('cl3events::boolean(visible)', generated[0])
        self.assertNotIn('cl3events', generated[2])

    def test_complex_payloads_copy_data_without_addresses(self):
        self.assertEqual(event_parameters('ICvUnit1*')[0][2], 'cl3_arg0')
        captured = event_capture('engine', 'TradeVisuals_NewRoute', 'int nPlots, int x[], int y[]')
        self.assertIn('integers(x, nPlots)', captured)
        self.assertIn('integers(y, nPlots)', captured)
        captured = event_capture('ui', 'AddPopup', 'int iIntArraySize, const int *pIntArray, int iBoolArraySize, const bool *pBoolArray')
        self.assertIn('integers(pIntArray, iIntArraySize)', captured)
        self.assertIn('booleans(pBoolArray, iBoolArraySize)', captured)
        self.assertIn('opaque(source != NULL)', event_capture('ui', 'SetScratchDeal', 'ICvDeal1* source'))

    def test_all_implemented_event_callbacks_are_captured(self):
        source = Path(__file__).with_name('host.cpp').read_text()
        count = 0
        for block in re.finditer(r'^struct (UserInterface|Engine) : \w+Stubs \{(.*?)^\};', source, re.S | re.M):
            prefix = 'ui' if block[1] == 'UserInterface' else 'engine'
            for method in re.finditer(r'(\w+(?:\s*\*)?)\s+(\w+)\(([^()]*)\)\s*(?:const\s*)?override\s*\{(.*?)(?=\n    [^ \n]|$)', block[2], re.S):
                if not event_method(prefix, method[2], method[1]):
                    continue
                self.assertIn(f'cl3_event("{prefix}", "{prefix}.{method[2]}")', method[4])
                count += 1
        self.assertEqual(count, 49)  # Original 41 + seven CL5 callbacks + CL7 animation-reset request.


if __name__ == '__main__':
    unittest.main()
