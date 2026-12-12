def risk(severity, occurrence, detection):
    values=(severity,occurrence,detection)
    if any(type(x) is not int or not 1<=x<=10 for x in values):
        raise ValueError("Risk factors must be integers 1-10")
    return severity*occurrence*detection

import unittest
class EngineTests(unittest.TestCase):
    def test_core(self):
        self.assertEqual(risk(3,4,5),60)
        with self.assertRaises(ValueError): risk(0,4,5)
if __name__ == '__main__':
    unittest.main()
