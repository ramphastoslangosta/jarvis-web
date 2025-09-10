#!/usr/bin/env python3
"""
Google Calendar Integration for Jarvis
=====================================

Este módulo maneja la integración con Google Calendar usando OAuth2.
"""

import os
import pickle
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Scopes necesarios para Calendar API
SCOPES = [
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/calendar.events.readonly'
]

class GoogleCalendarClient:
    """Cliente para integración con Google Calendar"""
    
    def __init__(self, credentials_file: str = "../jarvis-data/credentials/google_credentials.json"):
        self.credentials_file = Path(credentials_file)
        self.token_file = Path("../jarvis-data/credentials/google_token.pickle")
        self.service = None
        self.creds = None
        
        # Crear directorio de credenciales si no existe
        self.credentials_file.parent.mkdir(parents=True, exist_ok=True)
        
    def authenticate(self) -> bool:
        """
        Autentica con Google Calendar API usando OAuth2
        Returns True si la autenticación es exitosa
        """
        
        try:
            # Cargar token existente si existe
            if self.token_file.exists():
                with open(self.token_file, 'rb') as token:
                    self.creds = pickle.load(token)
            
            # Si no hay credenciales válidas, solicitar autenticación
            if not self.creds or not self.creds.valid:
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    console.print("[cyan]🔄 Renovando token de Google Calendar...[/cyan]")
                    self.creds.refresh(Request())
                else:
                    if not self.credentials_file.exists():
                        console.print(f"[red]❌ Archivo de credenciales no encontrado: {self.credentials_file}[/red]")
                        console.print("[yellow]📋 Sigue estas instrucciones para configurar Google Calendar:[/yellow]")
                        self._print_setup_instructions()
                        return False
                    
                    console.print("[cyan]🔑 Iniciando proceso de autenticación OAuth2...[/cyan]")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), SCOPES
                    )
                    self.creds = flow.run_local_server(port=0)
                
                # Guardar credenciales para próximas ejecuciones
                with open(self.token_file, 'wb') as token:
                    pickle.dump(self.creds, token)
                    
                console.print("[green]✅ Autenticación exitosa con Google Calendar[/green]")
            
            # Crear servicio de Calendar API
            self.service = build('calendar', 'v3', credentials=self.creds)
            return True
            
        except FileNotFoundError:
            console.print(f"[red]❌ Archivo de credenciales no encontrado: {self.credentials_file}[/red]")
            self._print_setup_instructions()
            return False
        except Exception as e:
            console.print(f"[red]❌ Error durante autenticación: {e}[/red]")
            return False
    
    def _print_setup_instructions(self):
        """Imprime instrucciones para configurar Google Calendar"""
        
        instructions = """
[bold cyan]📋 CONFIGURACIÓN DE GOOGLE CALENDAR API[/bold cyan]

[bold yellow]Paso 1: Crear proyecto en Google Cloud Console[/bold yellow]
1. Ve a: https://console.cloud.google.com/
2. Crea un nuevo proyecto o selecciona uno existente
3. Nombre sugerido: "Jarvis AI Assistant"

[bold yellow]Paso 2: Habilitar Calendar API[/bold yellow]
1. En el panel de APIs y servicios, busca "Google Calendar API"
2. Haz clic en "HABILITAR"

[bold yellow]Paso 3: Crear credenciales OAuth2[/bold yellow]
1. Ve a "Credenciales" en el menú lateral
2. Clic en "CREAR CREDENCIALES" > "ID de cliente de OAuth 2.0"
3. Tipo de aplicación: "Aplicación de escritorio"
4. Nombre: "Jarvis Calendar Client"

[bold yellow]Paso 4: Descargar y configurar[/bold yellow]
1. Descarga el archivo JSON de credenciales
2. Renómbralo a "google_credentials.json"
3. Muévelo a: .jarvis/credentials/google_credentials.json

[bold green]Una vez completado, ejecuta este script nuevamente.[/bold green]
        """
        
        console.print(Panel(instructions, title="[bold red]Configuración Requerida[/bold red]", border_style="red"))
    
    def get_events(self, hours_ahead: int = 24, max_results: int = 20) -> List[Dict[str, Any]]:
        """
        Obtiene eventos del calendario para las próximas N horas
        
        Args:
            hours_ahead: Horas hacia adelante para buscar eventos
            max_results: Máximo número de eventos a retornar
        
        Returns:
            Lista de eventos del calendario
        """
        
        if not self.service:
            console.print("[red]❌ Servicio de Calendar no inicializado. Ejecuta authenticate() primero.[/red]")
            return []
        
        try:
            # Calcular timeframes
            now = datetime.utcnow()
            time_min = now.isoformat() + 'Z'
            time_max = (now + timedelta(hours=hours_ahead)).isoformat() + 'Z'
            
            console.print(f"[cyan]📅 Obteniendo eventos desde ahora hasta {hours_ahead} horas...[/cyan]")
            
            # Llamada a Calendar API
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            console.print(f"[green]✅ Encontrados {len(events)} eventos[/green]")
            
            # Procesar eventos
            processed_events = []
            for event in events:
                processed_event = self._process_event(event)
                if processed_event:
                    processed_events.append(processed_event)
            
            return processed_events
            
        except HttpError as error:
            console.print(f"[red]❌ Error de API de Google Calendar: {error}[/red]")
            return []
        except Exception as e:
            console.print(f"[red]❌ Error obteniendo eventos: {e}[/red]")
            return []
    
    def _process_event(self, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Procesa un evento raw de Google Calendar a formato de Jarvis
        
        Args:
            event: Evento raw de Google Calendar API
        
        Returns:
            Evento procesado o None si no se puede procesar
        """
        
        try:
            # Extraer información básica
            title = event.get('summary', 'Sin título')
            description = event.get('description', '')
            location = event.get('location', '')
            
            # Procesar fechas/horas
            start = event['start']
            end = event['end']
            
            # Manejar eventos de todo el día vs eventos con hora específica
            if 'dateTime' in start:
                start_time = datetime.fromisoformat(start['dateTime'].replace('Z', '+00:00'))
                end_time = datetime.fromisoformat(end['dateTime'].replace('Z', '+00:00'))
                all_day = False
            else:
                start_time = datetime.fromisoformat(start['date'] + 'T00:00:00')
                end_time = datetime.fromisoformat(end['date'] + 'T23:59:59')
                all_day = True
            
            # Calcular duración
            duration_minutes = int((end_time - start_time).total_seconds() / 60)
            
            # Determinar estado del evento
            now = datetime.now(start_time.tzinfo) if start_time.tzinfo else datetime.now()
            
            if now < start_time:
                status = "upcoming"
            elif start_time <= now <= end_time:
                status = "ongoing"
            else:
                status = "completed"
            
            return {
                'title': title,
                'description': description,
                'location': location,
                'start_time': start_time,
                'end_time': end_time,
                'duration_minutes': duration_minutes,
                'all_day': all_day,
                'status': status,
                'start_formatted': start_time.strftime('%H:%M' if not all_day else 'Todo el día'),
                'end_formatted': end_time.strftime('%H:%M' if not all_day else 'Todo el día'),
                'date_formatted': start_time.strftime('%Y-%m-%d'),
                'google_event_id': event['id'],
                'attendees': len(event.get('attendees', [])),
                'created': event.get('created', ''),
                'updated': event.get('updated', '')
            }
            
        except Exception as e:
            console.print(f"[yellow]⚠️ Error procesando evento {event.get('id', 'unknown')}: {e}[/yellow]")
            return None
    
    def get_free_time_blocks(self, hours_ahead: int = 24, work_hours: tuple = (9, 18)) -> List[Dict[str, Any]]:
        """
        Calcula bloques de tiempo libre entre eventos
        
        Args:
            hours_ahead: Horas hacia adelante para analizar
            work_hours: Tuple de (hora_inicio, hora_fin) para horario laboral
        
        Returns:
            Lista de bloques de tiempo libre
        """
        
        events = self.get_events(hours_ahead)
        if not events:
            return []
        
        # Filtrar solo eventos que no sean de todo el día
        timed_events = [e for e in events if not e['all_day'] and e['status'] != 'completed']
        
        if not timed_events:
            return []
        
        # Ordenar eventos por hora de inicio
        timed_events.sort(key=lambda x: x['start_time'])
        
        free_blocks = []
        work_start, work_end = work_hours
        
        # Analizar espacios entre eventos
        for i in range(len(timed_events) - 1):
            current_end = timed_events[i]['end_time']
            next_start = timed_events[i + 1]['start_time']
            
            # Solo considerar bloques en horario laboral
            if (current_end.hour >= work_start and 
                next_start.hour <= work_end and 
                current_end.date() == next_start.date()):
                
                gap_minutes = int((next_start - current_end).total_seconds() / 60)
                
                if gap_minutes >= 30:  # Solo bloques de 30+ minutos
                    free_blocks.append({
                        'start': current_end.strftime('%H:%M'),
                        'end': next_start.strftime('%H:%M'),
                        'duration': gap_minutes,
                        'date': current_end.strftime('%Y-%m-%d'),
                        'start_time': current_end,
                        'end_time': next_start
                    })
        
        return free_blocks
    
    def display_events_table(self, events: List[Dict[str, Any]]):
        """Muestra eventos en una tabla formateada"""
        
        if not events:
            console.print("[yellow]📅 No hay eventos próximos[/yellow]")
            return
        
        table = Table(title="📅 Próximos Eventos de Google Calendar")
        table.add_column("Hora", style="cyan", width=12)
        table.add_column("Evento", style="white", width=30)
        table.add_column("Duración", style="green", width=10)
        table.add_column("Estado", style="yellow", width=12)
        
        for event in events:
            # Determinar color del estado
            status_color = {
                "upcoming": "blue",
                "ongoing": "green", 
                "completed": "dim"
            }.get(event['status'], "white")
            
            duration_str = f"{event['duration_minutes']}min"
            if event['all_day']:
                duration_str = "Todo el día"
            
            table.add_row(
                event['start_formatted'],
                event['title'][:30],
                duration_str,
                f"[{status_color}]{event['status'].title()}[/{status_color}]"
            )
        
        console.print(table)


# Funciones de utilidad para integración con Jarvis

async def collect_google_calendar_events(hours_ahead: int = 24) -> Dict[str, Any]:
    """
    Función principal para recolectar datos de Google Calendar
    Compatible con el sistema DataCollectors de Jarvis
    
    Args:
        hours_ahead: Horas hacia adelante para obtener eventos
    
    Returns:
        Diccionario con datos de calendario formateados para Jarvis
    """
    
    try:
        # Inicializar cliente
        calendar_client = GoogleCalendarClient()
        
        # Intentar autenticar
        if not calendar_client.authenticate():
            console.print("[yellow]⚠️ No se pudo autenticar con Google Calendar, usando datos mock[/yellow]")
            return _get_mock_calendar_data()
        
        # Obtener eventos
        events = calendar_client.get_events(hours_ahead)
        free_blocks = calendar_client.get_free_time_blocks(hours_ahead)
        
        # Procesar para formato de Jarvis
        meetings_today = []
        for event in events:
            if event['status'] in ['upcoming', 'ongoing']:
                meetings_today.append({
                    'title': event['title'],
                    'time': event['start_formatted'],
                    'duration': event['duration_minutes'],
                    'location': event['location'],
                    'status': event['status']
                })
        
        # Calcular tiempo total libre
        total_free_time = sum(block['duration'] for block in free_blocks)
        
        return {
            'meetings_today': meetings_today,
            'free_time_blocks': free_blocks,
            'focus_time_available': total_free_time,
            'total_events': len(events),
            'upcoming_events': len([e for e in events if e['status'] == 'upcoming']),
            'ongoing_events': len([e for e in events if e['status'] == 'ongoing']),
            'last_updated': datetime.now().isoformat(),
            'source': 'google_calendar_real'
        }
        
    except Exception as e:
        console.print(f"[red]❌ Error recolectando datos de Google Calendar: {e}[/red]")
        console.print("[yellow]⚠️ Usando datos mock como fallback[/yellow]")
        return _get_mock_calendar_data()


def _get_mock_calendar_data() -> Dict[str, Any]:
    """Datos mock de calendario para fallback"""
    return {
        'meetings_today': [
            {"title": "Daily Standup", "time": "09:00", "duration": 30, "location": "", "status": "upcoming"},
            {"title": "Code Review Session", "time": "14:00", "duration": 60, "location": "", "status": "upcoming"}
        ],
        'free_time_blocks': [
            {"start": "10:00", "end": "12:00", "duration": 120},
            {"start": "15:30", "end": "17:00", "duration": 90}
        ],
        'focus_time_available': 210,
        'total_events': 2,
        'upcoming_events': 2,
        'ongoing_events': 0,
        'last_updated': datetime.now().isoformat(),
        'source': 'mock_data'
    }


# Script de prueba independiente
if __name__ == "__main__":
    
    async def test_google_calendar():
        """Función de prueba para Google Calendar"""
        
        console.print("\n[bold blue]🧪 PROBANDO INTEGRACIÓN GOOGLE CALENDAR[/bold blue]\n")
        
        # Test 1: Recolección de datos
        calendar_data = await collect_google_calendar_events(48)
        
        if calendar_data['source'] == 'google_calendar_real':
            console.print("[bold green]✅ INTEGRACIÓN REAL FUNCIONANDO[/bold green]")
        else:
            console.print("[bold yellow]⚠️ USANDO DATOS MOCK[/bold yellow]")
        
        # Mostrar resultados
        console.print(f"\n[cyan]📊 Resumen de Calendario:[/cyan]")
        console.print(f"- Reuniones hoy: {len(calendar_data['meetings_today'])}")
        console.print(f"- Tiempo libre total: {calendar_data['focus_time_available']} minutos")
        console.print(f"- Bloques libres: {len(calendar_data['free_time_blocks'])}")
        
        # Mostrar reuniones
        if calendar_data['meetings_today']:
            table = Table(title="📅 Reuniones de Hoy")
            table.add_column("Hora", style="cyan")
            table.add_column("Evento", style="white")
            table.add_column("Duración", style="green")
            
            for meeting in calendar_data['meetings_today']:
                table.add_row(
                    meeting['time'],
                    meeting['title'],
                    f"{meeting['duration']}min"
                )
            
            console.print(table)
        
        # Mostrar bloques libres
        if calendar_data['free_time_blocks']:
            table = Table(title="🕐 Bloques de Tiempo Libre")
            table.add_column("Inicio", style="cyan")
            table.add_column("Fin", style="cyan")
            table.add_column("Duración", style="green")
            
            for block in calendar_data['free_time_blocks']:
                table.add_row(
                    block['start'],
                    block['end'],
                    f"{block['duration']}min"
                )
            
            console.print(table)
    
    import asyncio
    try:
        asyncio.run(test_google_calendar())
    except KeyboardInterrupt:
        console.print("\n[yellow]Test cancelado[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Error inesperado: {e}[/red]")