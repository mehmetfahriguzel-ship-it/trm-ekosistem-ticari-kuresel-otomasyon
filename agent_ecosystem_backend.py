#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sosyal İmece Ajan Ekosistemi Backend Sunucusu
FastAPI tabanlı yerel API sunucusu - SQLite veritabanı ile
1200+ ajan ekosistemi için merkezi veri yönetimi
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import sqlite3
import json
import os
from pathlib import Path

# FastAPI uygulaması
app = FastAPI(
    title="Sosyal İmece Ajan Ekosistemi API",
    description="1200+ ajan ekosistemi için yerel veri yönetim sistemi",
    version="1.0.0"
)

# CORS middleware - yerel geliştirme için
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Veritabanı yolu
DB_PATH = Path(__file__).parent / "agent_ecosystem.db"

# ============================================
# VERİTABANI BAŞLATMA
# ============================================

def init_database():
    """SQLite veritabanını başlatır ve tabloları oluşturur"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Ajanslar tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Ajanlar tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agency_id INTEGER,
            name TEXT NOT NULL,
            type TEXT,
            status TEXT DEFAULT 'idle',
            last_active TIMESTAMP,
            metadata TEXT,
            FOREIGN KEY (agency_id) REFERENCES agencies(id)
        )
    """)
    
    # Görevler tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',
            priority TEXT DEFAULT 'medium',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            result TEXT,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        )
    """)
    
    # Marka teklifleri tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS brand_proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_name TEXT NOT NULL,
            proposal_amount REAL,
            currency TEXT DEFAULT 'USD',
            status TEXT DEFAULT 'pending',
            agent_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        )
    """)
    
    # Müşteri talepleri tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            request_text TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            priority TEXT DEFAULT 'medium',
            agent_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            response TEXT,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        )
    """)
    
    # Takvim olayları tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calendar_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            event_date DATE NOT NULL,
            event_time TEXT,
            event_type TEXT,
            status TEXT DEFAULT 'scheduled',
            agent_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        )
    """)
    
    # Sistem durumu tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL UNIQUE,
            metric_value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    print(f"✅ Veritabanı başlatıldı: {DB_PATH}")

# ============================================
# PYDANTIC MODELLER
# ============================================

class Agency(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "active"

class Agent(BaseModel):
    agency_id: Optional[int] = None
    name: str
    type: Optional[str] = None
    status: str = "idle"
    metadata: Optional[Dict[str, Any]] = None

class Task(BaseModel):
    agent_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    status: str = "pending"
    priority: str = "medium"

class BrandProposal(BaseModel):
    brand_name: str
    proposal_amount: float
    currency: str = "USD"
    status: str = "pending"
    agent_id: Optional[int] = None
    notes: Optional[str] = None

class CustomerRequest(BaseModel):
    customer_name: Optional[str] = None
    request_text: str
    status: str = "pending"
    priority: str = "medium"
    agent_id: Optional[int] = None

class CalendarEvent(BaseModel):
    title: str
    description: Optional[str] = None
    event_date: str
    event_time: Optional[str] = None
    event_type: Optional[str] = None
    status: str = "scheduled"
    agent_id: Optional[int] = None

# ============================================
# VERİTABANI YARDIMCI FONKSİYONLARI
# ============================================

def get_db_connection():
    """Veritabanı bağlantısı döndürür"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def dict_from_row(row):
    """SQLite Row objesini dictionary'ye çevirir"""
    return dict(row) if row else None

# ============================================
# API ENDPOINTLERİ
# ============================================

@app.get("/")
async def root():
    """API ana sayfası"""
    return {
        "message": "Sosyal İmece Ajan Ekosistemi API",
        "version": "1.0.0",
        "status": "running",
        "database": str(DB_PATH)
    }

@app.get("/api/health")
async def health_check():
    """Sistem sağlık kontrolü"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database_exists": DB_PATH.exists()
    }

# ============================================
# AJANSLAR ENDPOINTLERİ
# ============================================

@app.post("/api/agencies")
async def create_agency(agency: Agency):
    """Yeni ajans oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO agencies (name, description, status) VALUES (?, ?, ?)",
            (agency.name, agency.description, agency.status)
        )
        conn.commit()
        agency_id = cursor.lastrowid
        return {"id": agency_id, "message": "Ajans oluşturuldu"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Bu isimde bir ajans zaten mevcut")
    finally:
        conn.close()

@app.get("/api/agencies")
async def get_agencies():
    """Tüm ajansları listeler"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM agencies ORDER BY created_at DESC")
    agencies = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return agencies

@app.get("/api/agencies/{agency_id}")
async def get_agency(agency_id: int):
    """Belirli bir ajansın detaylarını getirir"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM agencies WHERE id = ?", (agency_id,))
    agency = dict_from_row(cursor.fetchone())
    conn.close()
    if not agency:
        raise HTTPException(status_code=404, detail="Ajans bulunamadı")
    return agency

# ============================================
# AJANLAR ENDPOINTLERİ
# ============================================

@app.post("/api/agents")
async def create_agent(agent: Agent):
    """Yeni ajan oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    metadata_json = json.dumps(agent.metadata) if agent.metadata else None
    cursor.execute(
        "INSERT INTO agents (agency_id, name, type, status, metadata) VALUES (?, ?, ?, ?, ?)",
        (agent.agency_id, agent.name, agent.type, agent.status, metadata_json)
    )
    conn.commit()
    agent_id = cursor.lastrowid
    conn.close()
    return {"id": agent_id, "message": "Ajan oluşturuldu"}

@app.get("/api/agents")
async def get_agents(status: Optional[str] = None, agency_id: Optional[int] = None):
    """Ajanları listeler - filtreleme desteği ile"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM agents WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    if agency_id:
        query += " AND agency_id = ?"
        params.append(agency_id)
    
    query += " ORDER BY created_at DESC"
    cursor.execute(query, params)
    agents = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return agents

@app.put("/api/agents/{agent_id}/status")
async def update_agent_status(agent_id: int, status: str):
    """Ajan durumunu günceller"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE agents SET status = ?, last_active = CURRENT_TIMESTAMP WHERE id = ?",
        (status, agent_id)
    )
    conn.commit()
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Ajan bulunamadı")
    conn.close()
    return {"message": "Ajan durumu güncellendi"}

# ============================================
# GÖREVLER ENDPOINTLERİ
# ============================================

@app.post("/api/tasks")
async def create_task(task: Task):
    """Yeni görev oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (agent_id, title, description, status, priority) VALUES (?, ?, ?, ?, ?)",
        (task.agent_id, task.title, task.description, task.status, task.priority)
    )
    conn.commit()
    task_id = cursor.lastrowid
    conn.close()
    return {"id": task_id, "message": "Görev oluşturuldu"}

@app.get("/api/tasks")
async def get_tasks(status: Optional[str] = None, agent_id: Optional[int] = None):
    """Görevleri listeler"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    if agent_id:
        query += " AND agent_id = ?"
        params.append(agent_id)
    
    query += " ORDER BY created_at DESC"
    cursor.execute(query, params)
    tasks = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return tasks

@app.put("/api/tasks/{task_id}/status")
async def update_task_status(task_id: int, status: str, result: Optional[str] = None):
    """Görev durumunu günceller"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if status == "completed":
        cursor.execute(
            "UPDATE tasks SET status = ?, completed_at = CURRENT_TIMESTAMP, result = ? WHERE id = ?",
            (status, result, task_id)
        )
    else:
        cursor.execute(
            "UPDATE tasks SET status = ?, result = ? WHERE id = ?",
            (status, result, task_id)
        )
    
    conn.commit()
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Görev bulunamadı")
    conn.close()
    return {"message": "Görev durumu güncellendi"}

# ============================================
# MARKA TEKLİFLERİ ENDPOINTLERİ
# ============================================

@app.post("/api/proposals")
async def create_proposal(proposal: BrandProposal):
    """Yeni marka teklifi oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO brand_proposals (brand_name, proposal_amount, currency, status, agent_id, notes) VALUES (?, ?, ?, ?, ?, ?)",
        (proposal.brand_name, proposal.proposal_amount, proposal.currency, proposal.status, proposal.agent_id, proposal.notes)
    )
    conn.commit()
    proposal_id = cursor.lastrowid
    conn.close()
    return {"id": proposal_id, "message": "Teklif oluşturuldu"}

@app.get("/api/proposals")
async def get_proposals(status: Optional[str] = None):
    """Marka tekliflerini listeler"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM brand_proposals WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC"
    cursor.execute(query, params)
    proposals = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return proposals

# ============================================
# MÜŞTERİ TALEPLERİ ENDPOINTLERİ
# ============================================

@app.post("/api/requests")
async def create_request(request: CustomerRequest):
    """Yeni müşteri talebi oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO customer_requests (customer_name, request_text, status, priority, agent_id) VALUES (?, ?, ?, ?, ?)",
        (request.customer_name, request.request_text, request.status, request.priority, request.agent_id)
    )
    conn.commit()
    request_id = cursor.lastrowid
    conn.close()
    return {"id": request_id, "message": "Talep oluşturuldu"}

@app.get("/api/requests")
async def get_requests(status: Optional[str] = None):
    """Müşteri taleplerini listeler"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM customer_requests WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC"
    cursor.execute(query, params)
    requests = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return requests

# ============================================
# TAKVİM OLAYLARI ENDPOINTLERİ
# ============================================

@app.post("/api/calendar")
async def create_event(event: CalendarEvent):
    """Yeni takvim olayı oluşturur"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO calendar_events (title, description, event_date, event_time, event_type, status, agent_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (event.title, event.description, event.event_date, event.event_time, event.event_type, event.status, event.agent_id)
    )
    conn.commit()
    event_id = cursor.lastrowid
    conn.close()
    return {"id": event_id, "message": "Takvim olayı oluşturuldu"}

@app.get("/api/calendar")
async def get_events(status: Optional[str] = None, event_date: Optional[str] = None):
    """Takvim olaylarını listeler"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM calendar_events WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    if event_date:
        query += " AND event_date = ?"
        params.append(event_date)
    
    query += " ORDER BY event_date ASC, event_time ASC"
    cursor.execute(query, params)
    events = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return events

# ============================================
# SİSTEM DURUMU ENDPOINTLERİ
# ============================================

@app.get("/api/dashboard")
async def get_dashboard_stats():
    """Dashboard istatistiklerini döndürür"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    # Ajan sayıları
    cursor.execute("SELECT COUNT(*) FROM agents")
    stats["total_agents"] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM agents WHERE status = 'active'")
    stats["active_agents"] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM agents WHERE status = 'idle'")
    stats["idle_agents"] = cursor.fetchone()[0]
    
    # Görev sayıları
    cursor.execute("SELECT COUNT(*) FROM tasks")
    stats["total_tasks"] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'pending'")
    stats["pending_tasks"] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM tasks WHERE status = 'completed'")
    stats["completed_tasks"] = cursor.fetchone()[0]
    
    # Teklif sayıları
    cursor.execute("SELECT COUNT(*) FROM brand_proposals")
    stats["total_proposals"] = cursor.fetchone()[0]
    cursor.execute("SELECT SUM(proposal_amount) FROM brand_proposals WHERE status = 'accepted'")
    result = cursor.fetchone()[0]
    stats["total_revenue"] = float(result) if result else 0.0
    
    # Müşteri talepleri
    cursor.execute("SELECT COUNT(*) FROM customer_requests")
    stats["total_requests"] = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM customer_requests WHERE status = 'pending'")
    stats["pending_requests"] = cursor.fetchone()[0]
    
    conn.close()
    return stats

@app.get("/api/status/export")
async def export_status_json():
    """Tüm sistemi JSON olarak dışa aktarır"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    export_data = {
        "timestamp": datetime.now().isoformat(),
        "agencies": [],
        "agents": [],
        "tasks": [],
        "proposals": [],
        "requests": [],
        "calendar": []
    }
    
    cursor.execute("SELECT * FROM agencies")
    export_data["agencies"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM agents")
    export_data["agents"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM tasks")
    export_data["tasks"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM brand_proposals")
    export_data["proposals"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM customer_requests")
    export_data["requests"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM calendar_events")
    export_data["calendar"] = [dict_from_row(row) for row in cursor.fetchall()]
    
    conn.close()
    return export_data

# ============================================
# BAŞLATMA
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    # Veritabanını başlat
    init_database()
    
    # Sunucuyu başlat
    print("=" * 60)
    print("SOSYAL IMECE AJAN EKOSISTEMI BACKEND")
    print("=" * 60)
    print("FastAPI sunucusu başlatılıyor...")
    print("API Dokümantasyonu: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
