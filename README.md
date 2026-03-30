# Unumbio Technical Test - Solución

Este repositorio contiene la solución a las pruebas técnicas de Web Scraping y Procesamiento de PDF para la postulación en Unumbio.

## Estructura del Proyecto
- `scraper_camboya.py`: Script asíncrono para la extracción de imágenes desde la SPA de Cambodia IP.
- `procesador_pdf.py`: Script para la extracción estructurada de datos desde el boletín en formato JSON.
- `requirements.txt`: Dependencias necesarias para ejecutar el proyecto.
- `output/`: Carpeta que contiene los entregables generados (imágenes descargadas y JSON final).

---

## 1. Web Scraping (Camboya IP)

### Instalación y Ejecución
1. Instalar dependencias: `pip install -r requirements.txt`
2. Instalar el navegador para Playwright: `playwright install chromium`
3. Ejecutar el script: `python scraper_camboya.py`

### Proceso de Pensamiento e Ingeniería Inversa
Al analizar el portal (una Single Page Application), se detectó que las peticiones directas a la API eran rechazadas con errores 500 y 404. Mediante la inspección del tráfico de red (Network Tab), se descubrió lo siguiente:
1. **Protección CSRF y Sesión:** El backend (Laravel) requiere la validación de la sesión mediante cookies y la inyección obligatoria del header `X-XSRF-TOKEN` desencriptado, junto con `X-Requested-With: XMLHttpRequest`.
2. **Estructura de Payload:** El endpoint de búsqueda (`/api/v1/web/trademark-search`) exige un JSON profundamente anidado (`filter`, `advanceSearch`), rechazando peticiones que no cumplan con este esquema exacto.
3. **Endpoint de Binarios:** Las imágenes no se sirven en la ruta genérica de la API, sino a través de un endpoint dedicado (`/trademark-logo/{id}?type=ts_logo_thumbnail`) utilizando el ID interno del registro.

**Decisión Técnica:** Se implementó una arquitectura híbrida. Se utiliza `Playwright` en modo headless **únicamente** para el handshake inicial: navegar, renderizar el JS y capturar las cookies y tokens reales de sesión. Luego, el navegador se cierra para liberar memoria y se inyecta este contexto de seguridad en un cliente `httpx` asíncrono. Esto permite realizar las peticiones POST y GET de manera directa, logrando una extracción concurrente, rápida y con un consumo mínimo de recursos, simulando perfectamente a un cliente humano.

---

## 2. Procesamiento de PDF

### Ejecución
1. Asegurarse de tener el archivo `BUL_EM_TM_2024000007_001.json` en la raíz del proyecto.
2. Ejecutar el script: `python procesador_pdf.py`

### Proceso de Pensamiento y Lógica
Para transformar la data plana extraída por PDFPlumber en la estructura jerárquica solicitada, se aplicó la siguiente lógica:
1. **Ordenamiento Geométrico:** Los bloques de texto (`textboxhorizontal`) se ordenaron utilizando la coordenada `top`. Esto garantiza una lectura secuencial de arriba hacia abajo, reconstruyendo el flujo visual original del documento.
2. **Máquina de Estados (State Machine):** Se implementó un control de flujo que detecta dinámicamente el inicio de la sección `B.1.` y detiene la extracción al encontrar `B.2.` o el final de la sección.
3. **Mapeo de Códigos INID:** Una vez dentro de la sección correcta, el script agrupa los códigos (210, 111, 450, 400, etc.) asociándolos a un mismo registro hasta que un nuevo código 210 indica el comienzo de una nueva marca, estructurando los datos en el formato final requerido.

---
**Tiempo real invertido:** Aproximadamente 5 horas (incluyendo análisis de red, ingeniería inversa de la SPA, desarrollo, testing y documentación).