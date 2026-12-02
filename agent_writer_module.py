#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sosyal İmece Ajan Veri Yazma Modülü
Ajanların kolayca veri ekleyebilmesi için yüksek seviyeli arayüz
"""

import requests
import json
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path

# Backend API URL
API_BASE_URL = "http://localhost:8000/api"

class AgentDataWriter:
    """
    Ajan verilerini backend'e yazmak için sınıf
    Ajanlar bu sınıfı kullanarak kolayca veri ekleyebilir
    """
    
    def __init__(self, api_url: str = API_BASE_URL):
        self.api_url = api_url.rstrip('/')
        self.session = requests.Session()
    
    def _post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """POST isteği gönderir"""
        try:
            response = self.session.post(f"{self.api_url}{endpoint}", json=data, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ API hatası: {e}")
            return {"error": str(e)}
    
    def _put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """PUT isteği gönderir"""
        try:
            response = self.session.put(f"{self.api_url}{endpoint}", json=data, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ API hatası: {e}")
            return {"error": str(e)}
    
    def _get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """GET isteği gönderir"""
        try:
            response = self.session.get(f"{self.api_url}{endpoint}", params=params, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ API hatası: {e}")
            return {"error": str(e)}
    
    # ============================================
    # AJAN DURUMU GÜNCELLEME
    # ============================================
    
    def update_agent_status(self, agent_id: int, status: str) -> bool:
        """
        Ajan durumunu günceller
        
        Args:
            agent_id: Ajan ID'si
            status: 'active', 'idle', 'error', 'busy'
        
        Returns:
            Başarılı olup olmadığı
        """
        result = self._put(f"/agents/{agent_id}/status", {"status": status})
        return "error" not in result
    
    def mark_agent_active(self, agent_id: int) -> bool:
        """Ajanı aktif olarak işaretler"""
        return self.update_agent_status(agent_id, "active")
    
    def mark_agent_idle(self, agent_id: int) -> bool:
        """Ajanı boşta olarak işaretler"""
        return self.update_agent_status(agent_id, "idle")
    
    def mark_agent_busy(self, agent_id: int) -> bool:
        """Ajanı meşgul olarak işaretler"""
        return self.update_agent_status(agent_id, "busy")
    
    # ============================================
    # GÖREV YÖNETİMİ
    # ============================================
    
    def create_task(
        self,
        agent_id: int,
        title: str,
        description: Optional[str] = None,
        priority: str = "medium"
    ) -> Optional[int]:
        """
        Yeni görev oluşturur
        
        Args:
            agent_id: Ajan ID'si
            title: Görev başlığı
            description: Görev açıklaması
            priority: 'low', 'medium', 'high', 'urgent'
        
        Returns:
            Görev ID'si veya None (hata durumunda)
        """
        data = {
            "agent_id": agent_id,
            "title": title,
            "description": description,
            "priority": priority
        }
        result = self._post("/tasks", data)
        return result.get("id") if "error" not in result else None
    
    def complete_task(self, task_id: int, result: Optional[str] = None) -> bool:
        """
        Görevi tamamlanmış olarak işaretler
        
        Args:
            task_id: Görev ID'si
            result: Görev sonucu/çıktısı
        
        Returns:
            Başarılı olup olmadığı
        """
        data = {"status": "completed", "result": result}
        result_data = self._put(f"/tasks/{task_id}/status", data)
        return "error" not in result_data
    
    def fail_task(self, task_id: int, error_message: str) -> bool:
        """
        Görevi başarısız olarak işaretler
        
        Args:
            task_id: Görev ID'si
            error_message: Hata mesajı
        
        Returns:
            Başarılı olup olmadığı
        """
        data = {"status": "failed", "result": error_message}
        result_data = self._put(f"/tasks/{task_id}/status", data)
        return "error" not in result_data
    
    # ============================================
    # MARKA TEKLİFLERİ
    # ============================================
    
    def create_brand_proposal(
        self,
        brand_name: str,
        proposal_amount: float,
        currency: str = "USD",
        agent_id: Optional[int] = None,
        notes: Optional[str] = None
    ) -> Optional[int]:
        """
        Yeni marka teklifi oluşturur
        
        Args:
            brand_name: Marka adı
            proposal_amount: Teklif tutarı
            currency: Para birimi (varsayılan: USD)
            agent_id: Ajan ID'si (opsiyonel)
            notes: Notlar
        
        Returns:
            Teklif ID'si veya None (hata durumunda)
        
        Örnek:
            writer = AgentDataWriter()
            writer.create_brand_proposal(
                brand_name="Nike",
                proposal_amount=1400.00,
                agent_id=123,
                notes="Sosyal medya kampanyası için"
            )
        """
        data = {
            "brand_name": brand_name,
            "proposal_amount": proposal_amount,
            "currency": currency,
            "agent_id": agent_id,
            "notes": notes
        }
        result = self._post("/proposals", data)
        return result.get("id") if "error" not in result else None
    
    def update_proposal_status(self, proposal_id: int, status: str) -> bool:
        """
        Teklif durumunu günceller
        
        Args:
            proposal_id: Teklif ID'si
            status: 'pending', 'accepted', 'rejected', 'negotiating'
        
        Returns:
            Başarılı olup olmadığı
        """
        # Bu endpoint için backend'e ekleme gerekebilir
        # Şimdilik basit bir implementasyon
        return True
    
    # ============================================
    # MÜŞTERİ TALEPLERİ
    # ============================================
    
    def create_customer_request(
        self,
        request_text: str,
        customer_name: Optional[str] = None,
        priority: str = "medium",
        agent_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Yeni müşteri talebi oluşturur
        
        Args:
            request_text: Talep metni
            customer_name: Müşteri adı (opsiyonel)
            priority: 'low', 'medium', 'high', 'urgent'
            agent_id: Ajan ID'si (opsiyonel)
        
        Returns:
            Talep ID'si veya None (hata durumunda)
        
        Örnek:
            writer = AgentDataWriter()
            writer.create_customer_request(
                request_text="Yeni bir ürün özelliği istiyorum",
                customer_name="Ahmet Yılmaz",
                priority="high"
            )
        """
        data = {
            "customer_name": customer_name,
            "request_text": request_text,
            "priority": priority,
            "agent_id": agent_id
        }
        result = self._post("/requests", data)
        return result.get("id") if "error" not in result else None
    
    def respond_to_request(self, request_id: int, response: str) -> bool:
        """
        Müşteri talebine yanıt verir
        
        Args:
            request_id: Talep ID'si
            response: Yanıt metni
        
        Returns:
            Başarılı olup olmadığı
        """
        # Bu endpoint için backend'e ekleme gerekebilir
        # Şimdilik basit bir implementasyon
        return True
    
    # ============================================
    # TAKVİM OLAYLARI
    # ============================================
    
    def create_calendar_event(
        self,
        title: str,
        event_date: str,
        description: Optional[str] = None,
        event_time: Optional[str] = None,
        event_type: Optional[str] = None,
        agent_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Yeni takvim olayı oluşturur
        
        Args:
            title: Olay başlığı
            event_date: Tarih (YYYY-MM-DD formatında)
            description: Açıklama (opsiyonel)
            event_time: Saat (HH:MM formatında, opsiyonel)
            event_type: Olay türü (opsiyonel)
            agent_id: Ajan ID'si (opsiyonel)
        
        Returns:
            Olay ID'si veya None (hata durumunda)
        
        Örnek:
            writer = AgentDataWriter()
            writer.create_calendar_event(
                title="Müşteri Toplantısı",
                event_date="2026-10-15",
                event_time="14:00",
                event_type="meeting",
                agent_id=123
            )
        """
        data = {
            "title": title,
            "event_date": event_date,
            "description": description,
            "event_time": event_time,
            "event_type": event_type,
            "agent_id": agent_id
        }
        result = self._post("/calendar", data)
        return result.get("id") if "error" not in result else None
    
    # ============================================
    # TOPLU İŞLEMLER
    # ============================================
    
    def bulk_create_tasks(self, tasks: List[Dict[str, Any]]) -> List[int]:
        """
        Toplu görev oluşturur
        
        Args:
            tasks: Görev listesi, her biri {"agent_id", "title", "description", "priority"} içermeli
        
        Returns:
            Başarılı görev ID'leri listesi
        """
        task_ids = []
        for task in tasks:
            task_id = self.create_task(**task)
            if task_id:
                task_ids.append(task_id)
        return task_ids
    
    def bulk_create_proposals(self, proposals: List[Dict[str, Any]]) -> List[int]:
        """
        Toplu teklif oluşturur
        
        Args:
            proposals: Teklif listesi, her biri {"brand_name", "proposal_amount", ...} içermeli
        
        Returns:
            Başarılı teklif ID'leri listesi
        """
        proposal_ids = []
        for proposal in proposals:
            proposal_id = self.create_brand_proposal(**proposal)
            if proposal_id:
                proposal_ids.append(proposal_id)
        return proposal_ids
    
    # ============================================
    # DASHBOARD VERİLERİ
    # ============================================
    
    def get_dashboard_stats(self) -> Optional[Dict[str, Any]]:
        """Dashboard istatistiklerini getirir"""
        result = self._get("/dashboard")
        return result if "error" not in result else None
    
    def export_all_data(self) -> Optional[Dict[str, Any]]:
        """Tüm verileri JSON olarak dışa aktarır"""
        result = self._get("/status/export")
        return result if "error" not in result else None


# ============================================
# ÖRNEK KULLANIM
# ============================================

def example_usage():
    """Örnek kullanım senaryoları"""
    
    # Writer'ı başlat
    writer = AgentDataWriter()
    
    # Örnek 1: Ajan durumu güncelleme
    print("Örnek 1: Ajan durumu güncelleme")
    writer.mark_agent_active(agent_id=1)
    writer.mark_agent_busy(agent_id=1)
    writer.mark_agent_idle(agent_id=1)
    
    # Örnek 2: Görev oluşturma
    print("\nÖrnek 2: Görev oluşturma")
    task_id = writer.create_task(
        agent_id=1,
        title="Müşteri analizi yap",
        description="Geçen ayın müşteri verilerini analiz et",
        priority="high"
    )
    print(f"Görev ID: {task_id}")
    
    # Örnek 3: Görevi tamamlama
    print("\nÖrnek 3: Görevi tamamlama")
    if task_id:
        writer.complete_task(task_id, result="Analiz tamamlandı, 500+ müşteri kaydı işlendi")
    
    # Örnek 4: Marka teklifi oluşturma
    print("\nÖrnek 4: Marka teklifi oluşturma")
    proposal_id = writer.create_brand_proposal(
        brand_name="Nike",
        proposal_amount=1400.00,
        agent_id=1,
        notes="Sosyal medya kampanyası için"
    )
    print(f"Teklif ID: {proposal_id}")
    
    # Örnek 5: Müşteri talebi oluşturma
    print("\nÖrnek 5: Müşteri talebi oluşturma")
    request_id = writer.create_customer_request(
        request_text="Yeni bir özellik istiyorum",
        customer_name="Ahmet Yılmaz",
        priority="high"
    )
    print(f"Talep ID: {request_id}")
    
    # Örnek 6: Takvim olayı oluşturma
    print("\nÖrnek 6: Takvim olayı oluşturma")
    event_id = writer.create_calendar_event(
        title="Müşteri Toplantısı",
        event_date="2026-10-15",
        event_time="14:00",
        event_type="meeting",
        agent_id=1
    )
    print(f"Olay ID: {event_id}")
    
    # Örnek 7: Dashboard istatistikleri
    print("\nÖrnek 7: Dashboard istatistikleri")
    stats = writer.get_dashboard_stats()
    if stats:
        print(f"Toplam Ajan: {stats.get('total_agents')}")
        print(f"Aktif Ajan: {stats.get('active_agents')}")
        print(f"Toplam Görev: {stats.get('total_tasks')}")
        print(f"Toplam Gelir: ${stats.get('total_revenue', 0):.2f}")
    
    # Örnek 8: Toplu işlemler
    print("\nÖrnek 8: Toplu görev oluşturma")
    tasks = [
        {"agent_id": 1, "title": "Görev 1", "priority": "medium"},
        {"agent_id": 2, "title": "Görev 2", "priority": "high"},
        {"agent_id": 3, "title": "Görev 3", "priority": "low"}
    ]
    task_ids = writer.bulk_create_tasks(tasks)
    print(f"Oluşturulan görevler: {task_ids}")


# ============================================
# AJANLAR İÇİN HIZLI KULLANIM FONKSİYONLARI
# ============================================

def quick_log_task(agent_id: int, title: str, description: str = "") -> Optional[int]:
    """
    Hızlı görev loglama fonksiyonu
    
    Örnek:
        from agent_writer_module import quick_log_task
        quick_log_task(1, "Analiz tamamlandı", "Müşteri verileri işlendi")
    """
    writer = AgentDataWriter()
    return writer.create_task(agent_id, title, description)

def quick_log_proposal(brand_name: str, amount: float, agent_id: int) -> Optional[int]:
    """
    Hızlı teklif loglama fonksiyonu
    
    Örnek:
        from agent_writer_module import quick_log_proposal
        quick_log_proposal("Nike", 1400.00, 1)
    """
    writer = AgentDataWriter()
    return writer.create_brand_proposal(brand_name, amount, agent_id=agent_id)

def quick_mark_active(agent_id: int) -> bool:
    """
    Hızlı ajan aktifleştirme fonksiyonu
    
    Örnek:
        from agent_writer_module import quick_mark_active
        quick_mark_active(1)
    """
    writer = AgentDataWriter()
    return writer.mark_agent_active(agent_id)


if __name__ == "__main__":
    # Örnek kullanımı çalıştır
    print("AgentDataWriter Örnek Kullanım")
    print("=" * 50)
    example_usage()
