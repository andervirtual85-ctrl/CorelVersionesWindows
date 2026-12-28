# DiseñGraf+

Versión de desarrollo del editor/importador de diseños para Windows.

## Estado

Esta rama **develop** es para pruebas y correcciones. La rama **main** conserva la versión publicada de CorelVersionesWindows. No se suben documentos CDR de clientes ni datos personales de trabajos.

## Contenido inicial

- Importación y lectura de archivos CDR mediante el módulo de conversión.
- Edición directa de texto con doble clic y con **Ctrl+Shift+T**.
- Preparación del instalador mediante Inno Setup.
- Registro local de errores y apertura de borrador de correo para reportes.

## Compilar la prueba

1. Usa Python 3.10 de 64 bits.
2. Instala Inno Setup 6 si vas a generar el instalador.
3. Ejecuta `build/Crear_instalador.cmd`.
4. Antes de instalar, cierra DiseñGraf+.

## Créditos

DiseñGraf+ está basado en componentes del proyecto sK1. Esta copia fue modificada por **Richard Llontop** (`bkrvirtual@gmail.com`) para Imprenta Brian. Deben conservarse los avisos y las condiciones de las licencias originales de los componentes utilizados.

## Cómo colaborar

- Las pruebas se hacen en `develop`.
- Las correcciones se proponen mediante una rama `feature/nombre-del-cambio`.
- `main` se actualiza solo después de probar y revisar los cambios.
- No subas CDR de clientes, contraseñas, tokens ni carpetas de configuración del equipo.
