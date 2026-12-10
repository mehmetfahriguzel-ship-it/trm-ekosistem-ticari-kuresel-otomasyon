"""
Hastalık ve Patojen Frekansları Veritabanı Yöneticisi
"""

import json
import os

class HastalikFrekanslariVeritabani:
    def __init__(self, json_path=None):
        self.patogen_map = {}
        if json_path and os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    self.patogen_map = json.load(f)
            except Exception:
                self.patogen_map = self._default_db()
        else:
            self.patogen_map = self._default_db()

    def _default_db(self):
        return {
            "COVID-19 S1": {"freq": 120.5, "status": "locked"},
            "INFLUENZA H1N1": {"freq": 98.2, "status": "locked"},
            "HIV-1 RT": {"freq": 145.0, "status": "locked"},
            "HEPATIT B": {"freq": 110.0, "status": "scan"},
            "HERPES HSV-1": {"freq": 88.5, "status": "locked"},
            "EPSTEIN-BARR": {"freq": 92.0, "status": "locked"},
            "CANDIDA ALBICANS": {"freq": 354.0, "status": "active"},
            "BORRELIA": {"freq": 432.0, "status": "locked"}
        }