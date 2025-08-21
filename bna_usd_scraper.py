#!/usr/bin/env python3
"""
Script para descargar tipos de cambio USD del Banco Nación Argentina (BNA)
desde el sitio web oficial y guardarlos en un archivo Excel.

Autor: Script generado para consulta de divisas BNA
Fecha: 2025
"""

import argparse
import logging
import time
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Union
import sys

import requests
from bs4 import BeautifulSoup
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from dateutil.parser import parse as parse_date


# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class BNAScraperError(Exception):
    """Excepción personalizada para errores del scraper BNA"""
    pass


class BNAScraper:
    """Clase principal para realizar el scraping del BNA"""
    
    BASE_URL = "https://www.bna.com.ar/Cotizador/HistoricoPrincipales"
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }
    
    def __init__(self, timeout: int = 30, rate_limit_sleep: float = 0.4):
        self.timeout = timeout
        self.rate_limit_sleep = rate_limit_sleep
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, requests.exceptions.Timeout))
    )
    def fetch_html(self, fecha_ddmmyyyy: str) -> str:
        """
        Obtiene el HTML del endpoint BNA para una fecha específica.
        
        Args:
            fecha_ddmmyyyy: Fecha en formato dd/m/yyyy (ej: "21/8/2025")
        
        Returns:
            str: Contenido HTML de la respuesta
            
        Raises:
            BNAScraperError: Si la petición falla tras todos los reintentos
        """
        params = {
            'id': 'monedas',
            'fecha': fecha_ddmmyyyy,
            'filtroEuro': '1',
            'filtroDolar': '1'
        }
        
        try:
            logger.debug(f"Consultando BNA para fecha: {fecha_ddmmyyyy}")
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            if not response.text.strip():
                raise BNAScraperError(f"Respuesta vacía para fecha {fecha_ddmmyyyy}")
                
            return response.text
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error en petición HTTP para {fecha_ddmmyyyy}: {e}")
            raise
        except Exception as e:
            raise BNAScraperError(f"Error inesperado al consultar {fecha_ddmmyyyy}: {e}")
    
    def parse_venta_usd(self, html: str) -> List[Dict[str, Union[date, float]]]:
        """
        Parsea el HTML y extrae los datos de la tabla "Dolar U.S.A".
        
        Args:
            html: Contenido HTML a parsear
            
        Returns:
            List[Dict]: Lista de diccionarios con keys 'fecha' y 'venta'
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Buscar la tabla que contiene "Dolar U.S.A"
            usd_table = None
            tables = soup.find_all('table')
            
            for table in tables:
                # Buscar el texto "Dolar U.S.A" en la tabla
                if table.get_text().find('Dolar U.S.A') != -1:
                    usd_table = table
                    break
            
            if not usd_table:
                raise BNAScraperError("No se encontró la tabla 'Dolar U.S.A'")
            
            results = []
            
            # Buscar todas las filas de datos
            rows = usd_table.find_all('tr')
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 4:  # Esperamos: Monedas | Compra | Venta | Fecha
                    try:
                        # Verificar si es la fila de Dolar U.S.A
                        moneda_text = cells[0].get_text().strip()
                        if 'Dolar U.S.A' in moneda_text:
                            venta_text = cells[2].get_text().strip()
                            fecha_text = cells[3].get_text().strip()
                            
                            # Convertir venta a float
                            venta_value = float(venta_text.replace(',', '.'))
                            
                            # Parsear fecha (formato puede variar)
                            try:
                                fecha_obj = parse_date(fecha_text, dayfirst=True).date()
                            except:
                                # Intentar formato dd/mm/yyyy manualmente
                                fecha_parts = fecha_text.split('/')
                                if len(fecha_parts) == 3:
                                    day, month, year = map(int, fecha_parts)
                                    fecha_obj = date(year, month, day)
                                else:
                                    continue
                            
                            results.append({
                                'fecha': fecha_obj,
                                'venta': venta_value
                            })
                    except (ValueError, IndexError) as e:
                        logger.debug(f"Error procesando fila: {e}")
                        continue
            
            if not results:
                raise BNAScraperError("No se encontraron datos válidos en la tabla USD")
                
            return results
            
        except Exception as e:
            if isinstance(e, BNAScraperError):
                raise
            raise BNAScraperError(f"Error parseando HTML: {e}")
    
    def resolve_value_for_target(self, target_date: date, rows: List[Dict[str, Union[date, float]]]) -> Optional[float]:
        """
        Resuelve el valor de venta para una fecha objetivo usando SOLO coincidencias exactas.
        OPCIÓN A: Si BNA no tiene datos para esa fecha exacta → celda vacía (None)
        
        Args:
            target_date: Fecha objetivo
            rows: Lista de filas con datos de fecha y venta
            
        Returns:
            float o None: Valor de venta encontrado (solo coincidencias exactas)
        """
        if not rows:
            return None
        
        # Buscar SOLO coincidencia exacta
        for row in rows:
            if row['fecha'] == target_date:
                logger.debug(f"✓ Coincidencia exacta para {target_date}: {row['venta']}")
                return row['venta']
        
        # Si no hay coincidencia exacta, dejar vacío (OPCIÓN A)
        logger.debug(f"○ Sin datos BNA para {target_date} → celda vacía")
        return None
    
    def self_check(self) -> None:
        """
        Ejecuta verificaciones previas para validar el funcionamiento del scraper.
        
        Raises:
            AssertionError: Si alguna verificación falla
        """
        logger.info("Iniciando self-check...")
        
        test_cases = [
            ("20/8/2025", 1301.0),
            ("21/8/2025", 1315.0)
        ]
        
        for fecha_str, expected_value in test_cases:
            try:
                html = self.fetch_html(fecha_str)
                rows = self.parse_venta_usd(html)
                
                # Convertir fecha para buscar
                parts = fecha_str.split('/')
                test_date = date(int(parts[2]), int(parts[1]), int(parts[0]))
                
                value = self.resolve_value_for_target(test_date, rows)
                
                if value is None:
                    raise AssertionError(f"No se obtuvo valor para {fecha_str}")
                
                if abs(value - expected_value) > 0.001:  # Tolerancia para flotantes
                    raise AssertionError(f"Valor incorrecto para {fecha_str}: esperado {expected_value}, obtenido {value}")
                
                logger.info(f"✓ Self-check pasado para {fecha_str}: {value}")
                
                # Rate limiting
                time.sleep(self.rate_limit_sleep)
                
            except Exception as e:
                logger.error(f"Self-check falló para {fecha_str}")
                logger.error(f"URL: {self.BASE_URL}?id=monedas&fecha={fecha_str}&filtroEuro=1&filtroDolar=1")
                
                if hasattr(e, 'response') and e.response:
                    logger.error(f"Código HTTP: {e.response.status_code}")
                    html_preview = e.response.text[:1000] if len(e.response.text) > 1000 else e.response.text
                    logger.error(f"HTML recibido (primeros 1000 chars): {html_preview}")
                
                raise AssertionError(f"Self-check falló: {e}")
        
        # Test opcional para fecha futura (22/8/2025)
        try:
            logger.info("Ejecutando test opcional para fecha futura...")
            html = self.fetch_html("22/8/2025")
            rows = self.parse_venta_usd(html)
            test_date = date(2025, 8, 22)
            value = self.resolve_value_for_target(test_date, rows)
            
            if value == 1315.0:
                logger.info("✓ Test opcional pasado: fecha futura resuelve correctamente a valor anterior")
            else:
                logger.warning(f"Test opcional: fecha futura devolvió {value} en lugar de 1315.0")
                
        except Exception as e:
            logger.warning(f"Test opcional falló (no crítico): {e}")
        
        logger.info("Self-check completado exitosamente")
    
    def build_series(self, start_date: date, end_date: date) -> pd.DataFrame:
        """
        Construye la serie completa de datos entre las fechas especificadas.
        
        Args:
            start_date: Fecha de inicio (inclusive)
            end_date: Fecha de fin (inclusive)
            
        Returns:
            pd.DataFrame: DataFrame con las columnas requeridas
        """
        logger.info(f"Construyendo serie desde {start_date} hasta {end_date}")
        
        results = []
        failed_dates = []
        current_date = start_date
        processed_count = 0
        
        while current_date <= end_date:
            try:
                # Formato de fecha para la API (sin ceros a la izquierda)
                fecha_api = f"{current_date.day}/{current_date.month}/{current_date.year}"
                
                html = self.fetch_html(fecha_api)
                rows = self.parse_venta_usd(html)
                value = self.resolve_value_for_target(current_date, rows)
                
                results.append({
                    'Tipo de cambio (valor venta)': value,
                    'fecha': current_date.strftime('%Y-%m-%d')
                })
                
                processed_count += 1
                
                # Progreso cada 50 fechas
                if processed_count % 50 == 0:
                    logger.info(f"Procesadas {processed_count} fechas...")
                
                # Rate limiting
                time.sleep(self.rate_limit_sleep)
                
            except Exception as e:
                logger.error(f"Error procesando {current_date}: {e}")
                failed_dates.append(current_date)
                
                # Agregar fila vacía
                results.append({
                    'Tipo de cambio (valor venta)': None,
                    'fecha': current_date.strftime('%Y-%m-%d')
                })
            
            current_date += timedelta(days=1)
        
        # Reintentar fechas fallidas una vez más
        if failed_dates:
            logger.info(f"Reintentando {len(failed_dates)} fechas fallidas...")
            
            for retry_date in failed_dates:
                try:
                    fecha_api = f"{retry_date.day}/{retry_date.month}/{retry_date.year}"
                    html = self.fetch_html(fecha_api)
                    rows = self.parse_venta_usd(html)
                    value = self.resolve_value_for_target(retry_date, rows)
                    
                    # Actualizar en results
                    fecha_str = retry_date.strftime('%Y-%m-%d')
                    for result in results:
                        if result['fecha'] == fecha_str:
                            result['Tipo de cambio (valor venta)'] = value
                            logger.info(f"✓ Recuperada fecha {retry_date}")
                            break
                    
                    time.sleep(self.rate_limit_sleep)
                    
                except Exception as e:
                    logger.error(f"Error en reintento para {retry_date}: {e}")
        
        # Crear DataFrame
        df = pd.DataFrame(results)
        
        # Estadísticas finales
        total_days = len(df)
        with_data = df['Tipo de cambio (valor venta)'].notna().sum()
        empty_data = total_days - with_data
        
        logger.info(f"Resumen final:")
        logger.info(f"- Total días procesados: {total_days}")
        logger.info(f"- Con datos: {with_data}")
        logger.info(f"- Sin datos: {empty_data}")
        
        if empty_data > 0:
            logger.info(f"ℹ️  OPCIÓN A: {empty_data} fechas sin datos BNA (fines de semana/feriados)")
        
        return df


def main():
    """Función principal del script"""
    parser = argparse.ArgumentParser(
        description="Descarga tipos de cambio USD del BNA (OPCIÓN A: Solo datos exactos - fines de semana/feriados quedan vacíos)"
    )
    
    parser.add_argument(
        '--start',
        type=str,
        default='2024-01-01',
        help='Fecha de inicio en formato YYYY-MM-DD (default: 2024-01-01)'
    )
    
    parser.add_argument(
        '--end',
        type=str,
        default='2025-08-21',
        help='Fecha de fin en formato YYYY-MM-DD (default: 2025-08-21)'
    )
    
    parser.add_argument(
        '--outfile',
        type=str,
        help='Archivo de salida Excel (default: auto-generado basado en fechas)'
    )
    
    parser.add_argument(
        '--skip-check',
        action='store_true',
        help='Saltar el self-check inicial'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Habilitar logging detallado'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Validar fechas
        start_date = datetime.strptime(args.start, '%Y-%m-%d').date()
        end_date = datetime.strptime(args.end, '%Y-%m-%d').date()
        
        if start_date > end_date:
            logger.error("La fecha de inicio debe ser anterior o igual a la fecha de fin")
            return 1
        
        # Generar nombre de archivo si no se especificó (versión OPCIÓN A - solo datos exactos)
        if not args.outfile:
            args.outfile = f"bna_usd_vendedor_exactos_{args.start}_{args.end}.xlsx"
        
        logger.info(f"Iniciando scraping BNA USD desde {start_date} hasta {end_date}")
        logger.info(f"Archivo de salida: {args.outfile}")
        
        # Inicializar scraper
        scraper = BNAScraper()
        
        # Self-check
        if not args.skip_check:
            scraper.self_check()
        else:
            logger.info("Saltando self-check por solicitud del usuario")
        
        # Construir serie de datos
        df = scraper.build_series(start_date, end_date)
        
        # Guardar a Excel
        logger.info(f"Guardando resultados en {args.outfile}")
        
        with pd.ExcelWriter(args.outfile, engine='openpyxl') as writer:
            df.to_excel(
                writer,
                sheet_name='BNA USD vendedor',
                index=False
            )
        
        logger.info(f"✓ Proceso completado. Archivo guardado: {args.outfile}")
        logger.info(f"  Total de registros: {len(df)}")
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("Proceso interrumpido por el usuario")
        return 130
    except Exception as e:
        logger.error(f"Error crítico: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

