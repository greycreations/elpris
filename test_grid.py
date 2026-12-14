import unittest
import grid


class TariffTests(unittest.TestCase):
    def test_harryda_including_vat(self):
        raw = """Nedan gäller från och med 2024-04-01
        19,12 öre/kWh exkl. moms 23,90 öre/kWh inkl. moms
        <table>
        <tr><td>16A lgh</td><td>1640</td><td>2050</td></tr>
        <tr><td>16A</td><td>3720</td><td>4650</td></tr>
        <tr><td>20A</td><td>4640</td><td>5 800</td></tr>
        <tr><td>25A</td><td>5776</td><td>7220</td></tr>
        <tr><td>35A</td><td>7920</td><td>9900</td></tr></table>"""
        owner = 'Härryda Energi AB'
        self.assertIn(owner, grid.TOWNS['Härryda'])
        rates = grid.parse(owner, raw.encode(), 2026)
        self.assertEqual(rates['fixed']['20A'], 5800)
        self.assertEqual(rates['fixed']['16A lgh'], 2050)
        self.assertEqual(rates['rate'], 23.9)
        with self.assertRaises(ValueError):
            grid.parse(owner, raw.replace('5 800','800').encode(), 2026)

    def test_correct_year(self):
        part = 'Prislista Enkeltariff {} 16 A 5000 kr/år 20 A 6000 kr/år 25 A 7000 kr/år 35 A 9000 kr/år Övrig tid {} öre/kWh '
        raw = (part.format(2026,'44,5')+part.format(2027,'46,5')).encode()
        owner = 'Vattenfall Eldistribution AB'
        self.assertEqual(grid.parse(owner,raw,2026)['rate'],44.5)
        self.assertEqual(grid.parse(owner,raw,2027)['rate'],46.5)
