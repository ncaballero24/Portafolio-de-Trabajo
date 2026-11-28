# Automatización en Python · Reportes de Quantum

Generador de reportes mensuales de la gaceta [Quantum](../quantum). Convierte un archivo JSON en un Word editable con encabezado, ficha del periodo, resumen, secciones y pie de página. Esta versión adapta el generador original para reutilizarlo cada mes con datos distintos y desde cualquier carpeta.

## Uso

Desde esta carpeta, con Python 3.10 o posterior:

```powershell
python -m pip install -r requirements.txt
python crear_reporte.py ejemplo.json reporte.docx
```

Copia `ejemplo.json` y actualiza la organización, número de reporte, fecha, periodo, resumen y secciones. Cada sección lleva un `titulo` y una lista de `puntos`. Usa `--logo ruta/al/logo.png` para agregar una imagen al encabezado.

El programa valida los datos y conserva los archivos de salida existentes. El ejemplo contiene información ficticia y funciona sin una conexión a Quantum.
