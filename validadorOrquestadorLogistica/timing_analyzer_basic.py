#!/usr/bin/env python3
"""
Script básico para analizar métricas de tiempo (sin emojis).
Genera un reporte unificado con resumen de métricas y datos de ítems.
"""

from modelos.modelos import Item, ItemResponse, SessionLocal
from datetime import datetime
import statistics
import csv
import os

def create_reports_directory():
    """Crea el directorio de reportes si no existe."""
    reports_dir = "timing_reports"
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)
        print(f"Directorio creado: {reports_dir}")
    return reports_dir

def print_item_summary():
    """Muestra un resumen de los primeros 20 ítems con sus tiempos."""
    session = SessionLocal()
    try:
        # Obtener solo los primeros 20 items ordenados por fecha de inicio
        items = session.query(Item).order_by(Item.item_start_time.asc()).limit(20).all()
        
        print("\n" + "="*120)
        print("RESUMEN DE ITEMS - METRICAS DE TIEMPO (Primeros 20 registros)")
        print("="*120)
        print(f"{'ID':<15} {'Licencia':<15} {'Estado':<15} {'Inicio':<20} {'Fin':<20} {'Duracion(s)':<12} {'Transcurrido(s)':<15}")
        print("-"*120)
        
        completed_items = []
        pending_items = []
        current_time = datetime.utcnow()
        
        for item in items:
            start_str = item.item_start_time.strftime("%Y-%m-%d %H:%M:%S") if item.item_start_time else "N/A"
            end_str = item.item_end_time.strftime("%Y-%m-%d %H:%M:%S") if item.item_end_time else "PENDIENTE"
            
            duration = "N/A"
            elapsed = "N/A"
            
            if item.item_start_time and item.item_end_time:
                duration_seconds = (item.item_end_time - item.item_start_time).total_seconds()
                duration = f"{duration_seconds:.2f}"
                elapsed = f"{duration_seconds:.2f}"
                completed_items.append(duration_seconds)
            elif item.item_start_time:
                elapsed_seconds = (current_time - item.item_start_time).total_seconds()
                elapsed = f"{elapsed_seconds:.2f}"
                pending_items.append((item, elapsed_seconds))
            
            print(f"{item.id:<15} {item.licenceNumber:<15} {item.status:<15} {start_str:<20} {end_str:<20} {duration:<12} {elapsed:<15}")
        
        print("-"*120)
        
        # Obtener estadísticas de TODOS los items para el resumen
        all_items = session.query(Item).all()
        all_completed = []
        all_pending = []
        
        for item in all_items:
            if item.item_start_time and item.item_end_time:
                duration_seconds = (item.item_end_time - item.item_start_time).total_seconds()
                all_completed.append(duration_seconds)
            elif item.item_start_time:
                elapsed_seconds = (current_time - item.item_start_time).total_seconds()
                all_pending.append((item, elapsed_seconds))
        
        print(f"RESUMEN GENERAL (Todos los registros):")
        print(f"   Total de items: {len(all_items)}")
        print(f"   Completados: {len(all_completed)} ({len(all_completed)/len(all_items)*100:.1f}%)")
        print(f"   Pendientes: {len(all_pending)} ({len(all_pending)/len(all_items)*100:.1f}%)")
        
        if all_completed:
            print(f"\nESTADISTICAS DE DURACION:")
            print(f"   Promedio: {statistics.mean(all_completed):.2f} segundos ({statistics.mean(all_completed)/60:.1f} min)")
            print(f"   Minimo: {min(all_completed):.2f} segundos")
            print(f"   Maximo: {max(all_completed):.2f} segundos ({max(all_completed)/60:.1f} min)")
            if len(all_completed) > 1:
                print(f"   Mediana: {statistics.median(all_completed):.2f} segundos")
                print(f"   Desviacion estandar: {statistics.stdev(all_completed):.2f} segundos")
        
        return all_items, all_completed, all_pending
        
    except Exception as e:
        print(f"Error al obtener resumen: {e}")
        return [], [], []
    finally:
        session.close()

def check_failed_transactions(pending_items):
    """Identifica transacciones que pueden haber fallado."""
    if not pending_items:
        print("\nNo se encontraron transacciones pendientes.")
        return []
    
    print("\n" + "="*60)
    print("ANALISIS DE TRANSACCIONES PENDIENTES")
    print("="*60)
    
    failed_threshold = 300  # 5 minutos en segundos
    failed_items = []
    
    for item, elapsed_seconds in pending_items:
        elapsed_minutes = elapsed_seconds / 60
        
        if elapsed_seconds > failed_threshold:
            failed_items.append((item, elapsed_seconds))
            print(f"POSIBLE FALLO - ID: {item.id}")
            print(f"   Estado: {item.status}")
            print(f"   Inicio: {item.item_start_time}")
            print(f"   Tiempo transcurrido: {elapsed_minutes:.1f} minutos")
            print()
        else:
            print(f"PROCESANDO - ID: {item.id} ({elapsed_minutes:.1f} min)")
    
    if not failed_items:
        print("Todas las transacciones pendientes estan dentro del tiempo esperado.")
    else:
        print(f"Se encontraron {len(failed_items)} transacciones posiblemente fallidas.")
    
    return failed_items

def show_response_timing():
    """Muestra el timing de las respuestas de los orquestadores."""
    session = SessionLocal()
    try:
        responses = session.query(ItemResponse).order_by(ItemResponse.response_time.desc()).limit(20).all()
        
        if not responses:
            print("\nNo se encontraron respuestas de orquestadores.")
            return []
        
        print("\n" + "="*80)
        print("ÚLTIMAS 20 RESPUESTAS DE ORQUESTADORES")
        print("="*80)
        print(f"{'Item ID':<15} {'Licencia':<15} {'Estado':<15} {'Tiempo Respuesta':<20}")
        print("-"*80)
        
        for response in responses:
            time_str = response.response_time.strftime("%Y-%m-%d %H:%M:%S") if response.response_time else "N/A"
            print(f"{response.itemId:<15} {response.licenceNumber:<15} {response.status:<15} {time_str:<20}")
        
        return responses
        
    except Exception as e:
        print(f"❌ Error al mostrar timing de respuestas: {e}")
        return []
    finally:
        session.close()

def create_unified_report(items, completed_items, pending_items, failed_items):
    """Crea un reporte unificado con métricas de resumen y datos de ítems."""
    reports_dir = create_reports_directory()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unified_filename = f"{reports_dir}/reporte_unificado_{timestamp}.csv"
    
    try:
        with open(unified_filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # SECCIÓN 1: RESUMEN EJECUTIVO
            writer.writerow(['RESUMEN EJECUTIVO'])
            writer.writerow(['Metrica', 'Valor', 'Descripcion'])
            
            total_items = len(items)
            writer.writerow(['Total_Items', total_items, 'Numero total de items procesados'])
            writer.writerow(['Items_Completados', len(completed_items), 'Items completados exitosamente'])
            writer.writerow(['Items_Pendientes', len(pending_items), 'Items aun en procesamiento'])
            writer.writerow(['Items_Fallidos', len(failed_items), 'Items que posiblemente fallaron'])
            
            if total_items > 0:
                writer.writerow(['Porcentaje_Completados', f"{len(completed_items)/total_items*100:.1f}%", 'Porcentaje de exito'])
                writer.writerow(['Porcentaje_Pendientes', f"{len(pending_items)/total_items*100:.1f}%", 'Porcentaje pendiente'])
                writer.writerow(['Porcentaje_Fallidos', f"{len(failed_items)/total_items*100:.1f}%", 'Porcentaje de fallos'])
            
            # SECCIÓN 2: ESTADÍSTICAS DE DURACIÓN
            if completed_items:
                writer.writerow([''])
                writer.writerow(['ESTADISTICAS DE DURACION'])
                writer.writerow(['Metrica', 'Valor', 'Descripcion'])
                writer.writerow(['Tiempo_Promedio_Segundos', f"{statistics.mean(completed_items):.2f}", 'Duracion promedio en segundos'])
                writer.writerow(['Tiempo_Promedio_Minutos', f"{statistics.mean(completed_items)/60:.1f}", 'Duracion promedio en minutos'])
                writer.writerow(['Tiempo_Minimo_Segundos', f"{min(completed_items):.2f}", 'Duracion minima en segundos'])
                writer.writerow(['Tiempo_Maximo_Segundos', f"{max(completed_items):.2f}", 'Duracion maxima en segundos'])
                writer.writerow(['Tiempo_Maximo_Minutos', f"{max(completed_items)/60:.1f}", 'Duracion maxima en minutos'])
                
                if len(completed_items) > 1:
                    writer.writerow(['Tiempo_Mediana_Segundos', f"{statistics.median(completed_items):.2f}", 'Duracion mediana en segundos'])
                    writer.writerow(['Desviacion_Estandar', f"{statistics.stdev(completed_items):.2f}", 'Desviacion estandar de duracion'])
            
            # SECCIÓN 3: DISTRIBUCIÓN POR ESTADO
            status_counts = {}
            for item in items:
                status_counts[item.status] = status_counts.get(item.status, 0) + 1
            
            writer.writerow([''])
            writer.writerow(['DISTRIBUCION POR ESTADO'])
            writer.writerow(['Estado', 'Cantidad', 'Porcentaje'])
            for status, count in status_counts.items():
                percentage = count/total_items*100 if total_items > 0 else 0
                writer.writerow([status, count, f'{percentage:.1f}%'])
            
            # SECCIÓN 4: ITEMS FALLIDOS (SI EXISTEN)
            if failed_items:
                writer.writerow([''])
                writer.writerow(['ITEMS POSIBLEMENTE FALLIDOS'])
                writer.writerow(['Item_ID', 'Estado', 'Tiempo_Inicio', 'Tiempo_Transcurrido_Minutos'])
                for item, elapsed_seconds in failed_items:
                    elapsed_minutes = elapsed_seconds / 60
                    start_time = item.item_start_time.strftime('%Y-%m-%d %H:%M:%S') if item.item_start_time else 'N/A'
                    writer.writerow([item.id, item.status, start_time, f'{elapsed_minutes:.1f}'])
            
            # SECCIÓN 5: DATOS COMPLETOS DE ITEMS
            writer.writerow([''])
            writer.writerow(['DATOS COMPLETOS DE ITEMS'])
            writer.writerow(['Item_ID', 'Licencia', 'Estado', 'Tiempo_Inicio', 'Tiempo_Fin', 'Duracion_Legible', 'Completado'])
            
            for item in items:
                duration_readable = ""
                completed = item.item_end_time is not None
                
                if item.item_start_time and item.item_end_time:
                    duration_seconds = (item.item_end_time - item.item_start_time).total_seconds()
                    duration_minutes = duration_seconds / 60
                    
                    # Formatear duración de manera legible
                    if duration_seconds < 60:
                        duration_readable = f"{duration_seconds:.1f} seg"
                    else:
                        duration_readable = f"{duration_minutes:.1f} min"
                
                start_time = item.item_start_time.strftime('%Y-%m-%d %H:%M:%S') if item.item_start_time else ''
                end_time = item.item_end_time.strftime('%Y-%m-%d %H:%M:%S') if item.item_end_time else ''
                
                writer.writerow([
                    item.id,
                    item.licenceNumber,
                    item.status,
                    start_time,
                    end_time,
                    duration_readable,
                    'Si' if completed else 'No'
                ])
                
            # SECCIÓN 6: METADATOS
            writer.writerow([''])
            writer.writerow(['METADATOS DEL REPORTE'])
            writer.writerow(['Campo', 'Valor', 'Descripcion'])
            writer.writerow(['Fecha_Generacion', datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'Fecha y hora de generacion del reporte'])
            writer.writerow(['Total_Registros', total_items, 'Total de registros en la base de datos'])
            writer.writerow(['Umbral_Fallo_Minutos', '5', 'Umbral en minutos para considerar una transaccion como fallida'])
            writer.writerow(['Version_Script', 'timing_analyzer_basic.py', 'Script utilizado para generar el reporte'])
        
        print(f"Reporte unificado generado: {unified_filename}")
        return unified_filename
        
    except Exception as e:
        print(f"Error al crear reporte unificado: {e}")
        return None


def show_response_timing():
    """Muestra el timing de las respuestas de los orquestadores."""
    session = SessionLocal()
    try:
        responses = session.query(ItemResponse).order_by(ItemResponse.response_time.desc()).limit(20).all()
        
        if not responses:
            print("\nNo se encontraron respuestas de orquestadores.")
            return []
        
        print("\n" + "="*80)
        print("ULTIMAS 20 RESPUESTAS DE ORQUESTADORES")
        print("="*80)
        print(f"{'Item ID':<15} {'Licencia':<15} {'Estado':<15} {'Tiempo Respuesta':<20}")
        print("-"*80)
        
        for response in responses:
            time_str = response.response_time.strftime("%Y-%m-%d %H:%M:%S") if response.response_time else "N/A"
            print(f"{response.itemId:<15} {response.licenceNumber:<15} {response.status:<15} {time_str:<20}")
        
        return responses
        
    except Exception as e:
        print(f"Error al mostrar timing de respuestas: {e}")
        return []
    finally:
        session.close()


def main():
    """Función principal del script básico."""
    print("ANALIZADOR BASICO DE METRICAS DE TIEMPO - VALIDADOR ORQUESTADOR")
    print("Mostrando solo los primeros 20 registros mas recientes")
    print("Generando reporte unificado en CSV")
    print()
    
    # Análisis principal
    items, completed_items, pending_items = print_item_summary()
    failed_items = check_failed_transactions(pending_items)
    responses = show_response_timing()
    
    # Generar solo el reporte unificado
    print(f"\nGenerando reporte unificado...")
    unified_report = create_unified_report(items, completed_items, pending_items, failed_items)
    
    if unified_report:
        print(f"\nAnalisis completado exitosamente.")
        print(f"Reporte unificado disponible en: {unified_report}")
    else:
        print(f"\nError al generar el reporte unificado.")

if __name__ == "__main__":
    main()
