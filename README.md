# 🏦 BNA USD Scraper

Script robusto para descargar tipos de cambio del Dólar USD (divisa vendedor) del Banco Nación Argentina desde su sitio web oficial.

## 📋 Descripción

Este scraper descarga tipos de cambio día por día desde el 1 de enero de 2024 hasta la fecha actual, consultando la API del BNA y guardando los resultados en un archivo Excel con exactamente 2 columnas:

- `Tipo de cambio (valor venta)` (float)
- `fecha` (YYYY-MM-DD)

## ⚡ Instalación Rápida

1. **Instalar Python 3.11+** (o Python 3.13 recomendado)

2. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar:**
   ```bash
   python bna_usd_scraper.py
   ```

## 🚀 Uso Básico

### Comando Simple
```bash
python bna_usd_scraper.py
```
Genera: `bna_usd_vendedor_exactos_2024-01-01_2025-08-21.xlsx`

### Comando con Parámetros
```bash
python bna_usd_scraper.py --start 2024-01-01 --end 2024-12-31 --outfile mi_archivo.xlsx
```

### Parámetros Disponibles
- `--start YYYY-MM-DD`: Fecha de inicio (default: 2024-01-01)
- `--end YYYY-MM-DD`: Fecha de fin (default: 2025-08-21)  
- `--outfile archivo.xlsx`: Nombre del archivo de salida
- `--skip-check`: Saltar verificación inicial
- `--verbose`: Logging detallado

## 📊 Validación de Datos

Usa el script incluido para verificar la calidad de los datos:

```bash
python validar_excel.py
```

O especificando un archivo:
```bash
python validar_excel.py mi_archivo.xlsx
```

## 🎯 Características Clave

### ✅ **OPCIÓN A - Solo Datos Exactos**
- **Fines de semana/feriados**: Quedan vacíos (correcto)
- **Solo días hábiles**: Con valores reales del BNA  
- **Sin interpolación**: No inventa datos para días sin cotización

### 🛡️ **Robustez**
- **Self-check automático**: Verifica funcionamiento antes de empezar
- **Reintentos con backoff**: Maneja errores de red automáticamente
- **Rate limiting**: 0.4s entre requests (respetuoso con el servidor)
- **Headers realistas**: User-Agent de navegador moderno

### 📈 **Resultados Esperados**
Para el período 2024-01-01 a 2025-08-21:
- **Total**: 599 días
- **Con datos**: ~398 días hábiles
- **Sin datos**: ~201 días (fines de semana + feriados)
- **Cobertura**: ~66% (normal para días bancarios)

## 🔧 Estructura del Código

```python
# Funciones principales:
fetch_html(fecha)           # Descarga HTML del BNA
parse_venta_usd(html)       # Extrae datos de la tabla USD  
resolve_value_for_target()  # Solo coincidencias exactas (OPCIÓN A)
self_check()               # Verificación previa
build_series()             # Construye la serie completa
```

## 🌐 Endpoint Utilizado

**URL**: `https://www.bna.com.ar/Cotizador/HistoricoPrincipales`

**Parámetros**:
- `id=monedas`
- `fecha=dd/m/yyyy` (sin ceros a la izquierda)
- `filtroEuro=1`
- `filtroDolar=1`

## 📁 Archivos del Proyecto

```
📦 Proyecto BNA
├── 🐍 bna_usd_scraper.py     # Script principal ⭐
├── 📋 requirements.txt       # Dependencias Python
├── 🔍 validar_excel.py       # Validador de calidad
├── 📖 README.md              # Esta documentación
└── 📊 bna_usd_vendedor_exactos_*.xlsx  # Archivo resultado
```

## ⏱️ Tiempos de Ejecución

- **599 días (período completo)**: ~40-50 minutos
- **Rate limiting**: 0.4s entre requests
- **Reintentos**: Tiempo adicional si hay errores

## 🚨 Notas Importantes

### ✅ **Datos Correctos**
- Los decimales pueden ser .1, .2, .3, etc. (confirmado con BNA)
- Fines de semana vacíos es el comportamiento correcto
- Feriados sin datos es normal

### ⚠️ **Posibles Problemas**
- **Cambios en el sitio del BNA**: El scraper puede fallar si cambian la estructura HTML
- **Rate limiting**: Si es demasiado agresivo, el BNA puede bloquear temporalmente
- **Conexión de red**: Reintentos automáticos, pero conexión estable recomendada

## 🛠️ Mantenimiento

### Si el script falla:
1. **Verificar**: ¿Sigue funcionando el sitio del BNA?
2. **Probar**: Ejecutar con `--verbose` para más detalles
3. **Self-check**: ¿Pasa la verificación inicial?
4. **Validar**: Usar `validar_excel.py` en archivos existentes

### Actualizaciones futuras:
- El script está diseñado para ser robusto, pero si el BNA cambia su HTML drasticamente, puede requerir ajustes en `parse_venta_usd()`

## 📞 Soporte

Para problemas o dudas:
1. **Verificar logs**: El script es muy verboso sobre errores
2. **Validar datos**: Usar `validar_excel.py` 
3. **Revisar**: El endpoint del BNA sigue funcionando manualmente
4. **Contactar**: Al desarrollador original si persisten problemas

---

## 🎯 TL;DR para Uso Inmediato

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Ejecutar scraper
python bna_usd_scraper.py

# 3. Validar resultado  
python validar_excel.py

# 4. ¡Listo! Archivo Excel generado
```

**Resultado**: Un Excel limpio con tipos de cambio reales del BNA, sin datos inventados para fines de semana/feriados. ✨
