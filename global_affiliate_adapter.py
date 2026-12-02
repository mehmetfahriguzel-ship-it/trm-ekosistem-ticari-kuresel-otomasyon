from typing import Dict, Any
from trm_master_pipeline import master_siparis_ve_havuz_dongusu

EXCHANGE_RATES = {
    "TRY": 1.0,
    "USD": 35.5,
    "EUR": 38.5
}

def normalize_and_execute_global_sale(platform: str, raw_sale: Dict[str, Any], member_registry: list) -> Dict[str, Any]:
    currency = raw_sale.get("currency", "TRY").upper()
    rate = EXCHANGE_RATES.get(currency, 1.0)
    
    local_amount_tl = float(raw_sale.get("amount", 0.0)) * rate
    commission_rate = float(raw_sale.get("commission_rate", 0.22))
    
    normalized_order = {
        "sepet_id": f"{platform.upper()}-{raw_sale.get('txn_id', 'GEN-01')}",
        "uye_id": raw_sale.get("beneficiary_member_id", "APL-55-ALTIN"),
        "tutar": local_amount_tl,
        "komisyon_orani": commission_rate
    }
    
    return master_siparis_ve_havuz_dongusu(normalized_order, member_registry)

class GlobalAffiliateAdapter:
    """Ultra Nirvana Master entegrasyonu için Global Affiliate Sınıf Adaptörü"""
    def __init__(self, target_platform: str = "default"):
        self.target_platform = target_platform
        self.platform = target_platform

    def normalize_and_execute(self, raw_sale: Dict[str, Any], member_registry: list) -> Dict[str, Any]:
        return normalize_and_execute_global_sale(self.target_platform, raw_sale, member_registry)

    @staticmethod
    def static_normalize_and_execute(platform: str, raw_sale: Dict[str, Any], member_registry: list) -> Dict[str, Any]:
        return normalize_and_execute_global_sale(platform, raw_sale, member_registry)

    def generate_trackable_links(self, account_id: str, sku: str) -> str:
        """Master döngü için izlenebilir ortaklık bağlantısı üretir."""
        return f"https://trendurunlermarket.com/ref/{account_id}/sku/{sku}"

if __name__ == "__main__":
    from magazanolsun_webhook_bridge import MEMBER_REGISTRY
    global_test = {
        "platform": "clickbank_eu",
        "txn_id": "CB-99411",
        "beneficiary_member_id": "APL-55-ALTIN",
        "amount": 250.0,
        "currency": "EUR",
        "commission_rate": 0.25
    }
    res = normalize_and_execute_global_sale("clickbank", global_test, MEMBER_REGISTRY)
    import json
    print("🌍 Küresel Adaptör Test Sonucu:")
    print(json.dumps(res, ensure_ascii=False, indent=2))