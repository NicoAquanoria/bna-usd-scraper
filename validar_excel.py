#!/usr/bin/env python3
"""
Script de validación para verificar la calidad de los archivos Excel generados por bna_usd_scraper.py
Úsalo para verificar que los datos descargados sean correctos.
"""
import pandas as pd
import glob
from datetime import datetime

def validar_excel_bna(archivo_excel=None):
    """
    Valida la calidad de un archivo Excel generado por el scraper BNA
    
    Args:
        archivo_excel: Ruta al archivo Excel. Si no se especifica, busca automáticamente
    """
    
    # Si no se especifica archivo, buscar automáticamente
    if not archivo_excel:
        archivos = glob.glob('bna_usd_vendedor_exactos_*.xlsx')
        if not archivos:
            archivos = glob.glob('bna_usd_vendedor_*.xlsx')
        
        if not archivos:
            print("❌ No se encontraron archivos Excel de BNA en el directorio")
            return False
        
        # Usar el más reciente
        archivo_excel = max(archivos, key=lambda x: datetime.fromtimestamp(
            __import__('os').path.getmtime(x)
        ))
    
    print('🔍 VALIDADOR DE DATOS BNA USD')
    print('='*60)
    print(f'📁 Archivo: {archivo_excel}')
    
    try:
        # Cargar datos
        df = pd.read_excel(archivo_excel)
        df['fecha_dt'] = pd.to_datetime(df['fecha'])
        
        # Estadísticas básicas
        total = len(df)
        con_datos = df['Tipo de cambio (valor venta)'].notna().sum()
        sin_datos = total - con_datos
        cobertura = (con_datos / total) * 100
        
        print(f'\n📊 ESTADÍSTICAS GENERALES:')
        print(f'   📅 Período: {df["fecha"].min()} → {df["fecha"].max()}')
        print(f'   📈 Total días: {total:,}')
        print(f'   ✅ Con datos: {con_datos:,} ({cobertura:.1f}%)')
        print(f'   ○ Sin datos: {sin_datos:,} ({100-cobertura:.1f}%)')
        
        # Análisis de valores
        if con_datos > 0:
            valores = df['Tipo de cambio (valor venta)'].dropna()
            print(f'\n💰 ANÁLISIS DE VALORES:')
            print(f'   💵 Rango: ${valores.min():.1f} → ${valores.max():.1f}')
            print(f'   📊 Promedio: ${valores.mean():.1f}')
            print(f'   📊 Mediana: ${valores.median():.1f}')
            
            # Tendencia
            primer_valor = valores.iloc[0]
            ultimo_valor = valores.iloc[-1]
            crecimiento = ((ultimo_valor - primer_valor) / primer_valor) * 100
            print(f'   📈 Crecimiento total: {crecimiento:+.1f}%')
        
        # Análisis de distribución temporal
        print(f'\n🗓️  DISTRIBUCIÓN TEMPORAL:')
        
        # Fines de semana
        fines_semana = df[df['fecha_dt'].dt.dayofweek >= 5]
        fds_con_datos = fines_semana['Tipo de cambio (valor venta)'].notna().sum()
        fds_sin_datos = len(fines_semana) - fds_con_datos
        
        print(f'   🏖️  Fines de semana: {len(fines_semana)} total')
        print(f'      • Con datos: {fds_con_datos} {"❌ PROBLEMÁTICO" if fds_con_datos > 0 else "✅ CORRECTO"}')
        print(f'      • Sin datos: {fds_sin_datos} {"✅ CORRECTO" if fds_sin_datos > 0 else ""}')
        
        # Días hábiles sin datos (feriados)
        habiles = df[df['fecha_dt'].dt.dayofweek < 5]
        habiles_sin_datos = habiles['Tipo de cambio (valor venta)'].isna().sum()
        
        print(f'   🏦 Días hábiles sin datos: {habiles_sin_datos}')
        if habiles_sin_datos <= 35:
            print(f'      ✅ Cantidad razonable (feriados esperados)')
        else:
            print(f'      ⚠️  Cantidad alta, revisar si es normal')
        
        # Análisis de continuidad
        if con_datos > 1:
            df_ordenado = df[df['Tipo de cambio (valor venta)'].notna()].sort_values('fecha_dt')
            df_ordenado['cambio_pct'] = df_ordenado['Tipo de cambio (valor venta)'].pct_change() * 100
            
            cambios_grandes = df_ordenado[abs(df_ordenado['cambio_pct']) > 10]
            
            print(f'\n🔄 ANÁLISIS DE CONTINUIDAD:')
            print(f'   📊 Cambios >10% diarios: {len(cambios_grandes)}')
            
            if len(cambios_grandes) <= 5:
                print(f'      ✅ Continuidad buena')
            else:
                print(f'      ⚠️  Muchos saltos grandes')
                
            if len(cambios_grandes) > 0:
                print(f'   📋 Cambios más grandes:')
                for _, row in cambios_grandes.head(3).iterrows():
                    fecha = row['fecha']
                    valor = row['Tipo de cambio (valor venta)']
                    cambio = row['cambio_pct']
                    print(f'      • {fecha}: ${valor:.1f} ({cambio:+.1f}%)')
        
        # Evaluación final
        print(f'\n🎯 EVALUACIÓN FINAL:')
        
        puntos = 0
        criterios = []
        
        # Cobertura
        if cobertura >= 95:
            criterios.append("✅ Excelente cobertura")
            puntos += 25
        elif cobertura >= 90:
            criterios.append("✅ Buena cobertura")
            puntos += 20
        elif cobertura >= 80:
            criterios.append("⚠️  Cobertura aceptable")
            puntos += 15
        else:
            criterios.append("❌ Cobertura baja")
        
        # Fines de semana
        if fds_con_datos == 0:
            criterios.append("✅ Fines de semana correctos")
            puntos += 25
        else:
            criterios.append("❌ Fines de semana con datos")
        
        # Rango de valores
        if con_datos > 0 and 500 <= valores.min() and valores.max() <= 3000:
            criterios.append("✅ Valores razonables")
            puntos += 25
        elif con_datos > 0:
            criterios.append("⚠️  Algunos valores fuera de rango")
            puntos += 15
        
        # Continuidad
        if con_datos > 1 and len(cambios_grandes) <= 5:
            criterios.append("✅ Buena continuidad")
            puntos += 25
        elif con_datos > 1:
            criterios.append("⚠️  Algunos saltos grandes")
            puntos += 15
        
        for criterio in criterios:
            print(f'   {criterio}')
        
        print(f'\n🏆 PUNTUACIÓN: {puntos}/100')
        
        if puntos >= 90:
            print('   🥇 EXCELENTE - Datos de alta calidad')
            resultado = True
        elif puntos >= 70:
            print('   🥈 BUENO - Datos útiles con algunas reservas')
            resultado = True
        elif puntos >= 50:
            print('   🥉 ACEPTABLE - Datos utilizables pero revisar problemas')
            resultado = True
        else:
            print('   ❌ DEFICIENTE - Datos requieren corrección')
            resultado = False
        
        print('='*60)
        return resultado
        
    except Exception as e:
        print(f'❌ Error al validar archivo: {e}')
        return False

def main():
    """Función principal - puede recibir archivo como argumento"""
    import sys
    
    archivo = None
    if len(sys.argv) > 1:
        archivo = sys.argv[1]
    
    validar_excel_bna(archivo)

if __name__ == "__main__":
    main()
