import unittest

from scripts.build_main_draws import parse_draw


class DrawParserRegressionTests(unittest.TestCase):
    def test_atp_names_with_spaces_and_country_codes(self):
        text = """1         1 ZVEREV, Alexander            GER
2            VALLEJO, Adolfo Daniel PAR
21           DIAZ ACOSTA, Facundo ARG
23           TIRANTE, Thiago Agu… ARG
24        4  DE MINAUR, Alex              AUS"""
        rows = parse_draw(text, 32)
        by_position = {row["position"]: row for row in rows}
        self.assertEqual(by_position[1]["name"], "Zverev, Alexander")
        self.assertEqual(by_position[2]["name"], "Vallejo, Adolfo Daniel")
        self.assertEqual(by_position[21]["name"], "Diaz Acosta, Facundo")
        self.assertEqual(by_position[21]["country"], "ARG")
        self.assertEqual(by_position[24]["name"], "De Minaur, Alex")
        self.assertEqual(by_position[24]["country"], "AUS")
        self.assertIn("…", by_position[23]["name"])

    def test_wta_attached_country_and_adjacent_seed(self):
        text = """9      9 OSAKA, Naomi                        JPNN. Osaka 9
17     3 SABALENKA, Aryna
19 Q     Qualifer
20 WC    PRESTON, Taylah                    AUS"""
        rows = parse_draw(text, 64)
        by_position = {row["position"]: row for row in rows}
        self.assertEqual(by_position[9]["name"], "Osaka, Naomi")
        self.assertEqual(by_position[9]["country"], "JPN")
        self.assertEqual(by_position[17]["name"], "Sabalenka, Aryna")
        self.assertIsNone(by_position[17]["country"])
        self.assertEqual(by_position[19]["kind"], "qualifier")
        self.assertEqual(by_position[20]["entry"], "WC")
        self.assertEqual(by_position[20]["country"], "AUS")

    def test_byes_and_qualifiers(self):
        rows = parse_draw("2        Bye\n3 Q     Qualifier", 8)
        by_position = {row["position"]: row for row in rows}
        self.assertEqual(by_position[2]["kind"], "bye")
        self.assertEqual(by_position[3]["kind"], "qualifier")


if __name__ == "__main__":
    unittest.main()
