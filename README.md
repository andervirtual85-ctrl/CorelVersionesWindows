# CorelVersiones v1.0 para Windows

Aplicación de escritorio para guardar archivos CorelDRAW CDR en versiones anteriores mediante el CorelDRAW instalado en la computadora. El original se conserva intacto y el resultado sigue siendo CDR. Proyecto de Imprenta Brian, independiente del prototipo Android y de VideoPlus.

**Publicación de revisión para pruebas.** No se garantiza compatibilidad con todos los documentos ni con todas las versiones destino.

## Descargar el programa para PC

- [Descargar instalador CorelVersiones_Setup_1.0.0.exe](downloads/CorelVersiones_Setup_1.0.0.exe?raw=true)
- [Descargar EXE sin instalador CorelVersiones_v1.0.exe](downloads/CorelVersiones_v1.0.exe?raw=true)
- Para descargar el código completo: **Code → Download ZIP**.

El EXE directo necesita el mismo entorno de CorelDRAW que la versión instalada. Los ejecutables disponibles corresponden a la compilación revisada, no al prototipo Android. Sus hashes están en [downloads/SHA256SUMS.txt](downloads/SHA256SUMS.txt).

## Requisitos y uso

Windows con .NET Framework 4.x compatible (recomendado 4.8) y CorelDRAW instalado, con licencia y automatización COM operativas. No incluye CorelDRAW ni permite abrir por sí solo cualquier CDR moderno.

1. Ejecuta el instalador o el EXE directo.
2. Selecciona la instalación de CorelDRAW que realizará la conversión.
3. Agrega archivos CDR, una carpeta o arrástralos a la ventana.
4. Elige la versión destino y la carpeta de salida.
5. Pulsa **Convertir a CDR** y consulta **Registro** si ocurre un error.

La salida predeterminada es una carpeta `Convertidos_vXX` junto al original. Se numeran nombres repetidos, sin reemplazar archivos existentes. Se ofrecen destinos X7/v17, X6/v16, X5/v15 y X3/v13, además de otros: su disponibilidad depende del motor CorelDRAW seleccionado.

## Pruebas y límites conocidos

Las pruebas anteriores con un documento sintético y CorelDRAW v24.5 permitieron guardar y reabrir salidas v17, v16 y v15 en ese mismo motor, conservando una página y un objeto. El original quedó idéntico byte por byte. **v13 no generó archivo en esa prueba.** Esto no acredita fidelidad de diseños complejos ni apertura comprobada en X7/X6/X5/X3.

Se verificó compilación del EXE y del instalador y la interfaz básica. Falta probar el instalador en un equipo limpio, diseños complejos, fuentes, efectos, varias pantallas y escalas DPI. La llamada COM es síncrona y puede dejar la ventana temporalmente sin respuesta. El cierre automático de una instancia nueva de CorelDRAW requiere más pruebas.

## CDR modernos y error 0x80004005

Se trabaja con una copia temporal intacta. El reintento local conserva el contenedor y no altera bytes internos ni marcadores de versión para aparentar compatibilidad. Si el motor no puede abrir el archivo, debe usarse un CorelDRAW que sí pueda abrirlo y admita guardarlo en la versión deseada. El error 0x80004005 es genérico y no demuestra por sí solo que el archivo sea demasiado nuevo.

No existe en esta versión una transformación estructural validada que vuelva compatibles todos los CDR modernos. No se convierte a PDF. Mantener apariencia puede limitar la edición de ciertos objetos al bajar de versión.

Los registros se guardan en `%LOCALAPPDATA%\ImprentaBrian\CorelVersiones\Logs` y los diagnósticos en la carpeta `Diagnosticos` del mismo directorio.

## Modificar y compilar

Código principal: [CorelVersiones.cs](CorelVersiones.cs). Tecnología: C#, Windows Forms, .NET Framework, AnyCPU y COM STA. Logo e icono embebidos.

1. Descarga o clona este repositorio en Windows.
2. Ejecuta `CREAR_CORELVERSIONES_V1.0_EXE.cmd` con el compilador C# de .NET Framework disponible.
3. Para crear el instalador, instala Inno Setup 6 y ejecuta `CREAR_INSTALADOR_V1.0.cmd`.

Los CMD se usan para compilar; el programa se ejecuta directamente como EXE y no requiere PowerShell ni VBS. `Verify.cs` contiene las pruebas de desarrollo; sus pruebas COM crean documentos sintéticos y requieren CorelDRAW. No se ejecutan al abrir el programa.

El código se publica bajo [licencia MIT](LICENSE). Puedes descargarlo, modificarlo y redistribuirlo conservando el aviso de licencia. Las marcas y el software CorelDRAW pertenecen a sus titulares; CorelDRAW no forma parte de esta distribución. Para colaborar, consulta [CONTRIBUTING.md](CONTRIBUTING.md).

Sitio del proyecto: [programas.imprentabrian.com](https://programas.imprentabrian.com).
