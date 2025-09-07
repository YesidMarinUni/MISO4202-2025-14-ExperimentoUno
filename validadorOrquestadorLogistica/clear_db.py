#!/usr/bin/env python3
"""
Script para limpiar la base de datos.
Elimina todos los registros de las tablas 'items' e 'item_responses'.
"""

import argparse
from datetime import datetime
from modelos.modelos import SessionLocal, Item, ItemResponse


def count_records():
    """Cuenta los registros en ambas tablas"""
    session = SessionLocal()
    try:
        items_count = session.query(Item).count()
        responses_count = session.query(ItemResponse).count()
        return items_count, responses_count
    except Exception as e:
        print(f"Error contando registros: {e}")
        return 0, 0
    finally:
        session.close()


def clear_database(confirm=True):
    """
    Limpia todas las tablas de la base de datos.
    
    Args:
        confirm (bool): Si True, pide confirmación antes de eliminar
    """
    # Contar registros antes de limpiar
    items_before, responses_before = count_records()
    
    print(f"Registros encontrados:")
    print(f"  - Items: {items_before}")
    print(f"  - Item Responses: {responses_before}")
    print(f"  - Total: {items_before + responses_before}")
    
    if items_before == 0 and responses_before == 0:
        print("La base de datos ya está vacía.")
        return True
    
    if confirm:
        print("\n¿Estás seguro de que quieres eliminar TODOS los registros?")
        response = input("Escribe 'SI' para confirmar: ").strip()
        if response != 'SI':
            print("Operación cancelada.")
            return False
    
    session = SessionLocal()
    try:
        print(f"\nLimpiando base de datos...")
        
        # Eliminar todas las respuestas de items
        deleted_responses = session.query(ItemResponse).delete()
        print(f"  - Eliminadas {deleted_responses} respuestas de items")
        
        # Eliminar todos los items
        deleted_items = session.query(Item).delete()
        print(f"  - Eliminados {deleted_items} items")
        
        # Confirmar cambios
        session.commit()
        
        # Verificar que todo se eliminó
        items_after, responses_after = count_records()
        
        print(f"\nBase de datos limpiada exitosamente!")
        print(f"Registros eliminados:")
        print(f"  - Items: {deleted_items}")
        print(f"  - Item Responses: {deleted_responses}")
        print(f"  - Total eliminados: {deleted_items + deleted_responses}")
        
        if items_after == 0 and responses_after == 0:
            print("Verificación: La base de datos está completamente vacía.")
        else:
            print(f"Advertencia: Quedan {items_after + responses_after} registros en la BD.")
        
        return True
        
    except Exception as e:
        print(f"Error al limpiar la base de datos: {e}")
        session.rollback()
        return False
    finally:
        session.close()


def clear_specific_table(table_name, confirm=True):
    """
    Limpia una tabla específica.
    
    Args:
        table_name (str): Nombre de la tabla ('items' o 'item_responses')
        confirm (bool): Si True, pide confirmación antes de eliminar
    """
    session = SessionLocal()
    try:
        if table_name == 'items':
            model = Item
        elif table_name == 'item_responses':
            model = ItemResponse
        else:
            print(f"Tabla desconocida: {table_name}")
            return False
        
        count_before = session.query(model).count()
        print(f"Registros en tabla '{table_name}': {count_before}")
        
        if count_before == 0:
            print(f"La tabla '{table_name}' ya está vacía.")
            return True
        
        if confirm:
            print(f"\n¿Eliminar todos los {count_before} registros de '{table_name}'?")
            response = input("Escribe 'SI' para confirmar: ").strip()
            if response != 'SI':
                print("Operación cancelada.")
                return False
        
        deleted = session.query(model).delete()
        session.commit()
        
        print(f"Eliminados {deleted} registros de la tabla '{table_name}'")
        return True
        
    except Exception as e:
        print(f"Error al limpiar tabla '{table_name}': {e}")
        session.rollback()
        return False
    finally:
        session.close()


def main():
    parser = argparse.ArgumentParser(description="Limpia la base de datos del validador de logística")
    parser.add_argument(
        '--table', 
        choices=['items', 'item_responses', 'all'], 
        default='all',
        help="Tabla a limpiar (default: all)"
    )
    parser.add_argument(
        '--force', 
        action='store_true',
        help="No pedir confirmación antes de eliminar"
    )
    parser.add_argument(
        '--count-only', 
        action='store_true',
        help="Solo mostrar el conteo de registros sin eliminar nada"
    )
    
    args = parser.parse_args()
    
    print("Script de limpieza de base de datos")
    print("=" * 40)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Solo contar registros
    if args.count_only:
        items_count, responses_count = count_records()
        print(f"Conteo de registros:")
        print(f"  - Items: {items_count}")
        print(f"  - Item Responses: {responses_count}")
        print(f"  - Total: {items_count + responses_count}")
        return
    
    # Limpiar tabla específica o todas
    confirm = not args.force
    
    if args.table == 'all':
        success = clear_database(confirm=confirm)
    else:
        success = clear_specific_table(args.table, confirm=confirm)
    
    if success:
        print("\nOperación completada exitosamente!")
    else:
        print("\nLa operación falló.")
        exit(1)


if __name__ == "__main__":
    main()
