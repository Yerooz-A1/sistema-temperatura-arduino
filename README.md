# Sistema de Temperatura Arduino

Aplicación de escritorio para Windows x64 con dos interfaces dentro de una sola ventana:

- **Temperatura:** panel original de temperatura con detección automática de puerto COM y canal analógico.
- **Temperatura y humedad:** panel AM2302/DHT22 con lectura de temperatura y humedad.

Selecciona el panel en el menú de inicio y usa **Menú principal** para volver. Cada proyecto mantiene su código Python, sketch de Arduino y archivo Excel por separado.

## Instalación en Windows de 64 bits

1. Cierra la aplicación si ya está abierta. [Descarga el instalador más reciente](https://github.com/Yerooz-A1/sistema-temperatura-arduino/releases/latest/download/SistemaTemperatura-Instalador.exe) y ejecútalo. Incluye Python y las bibliotecas necesarias.
2. Conecta el Arduino Uno AVR compatible por USB y comprueba que Windows reconoce la placa. Cierra el monitor serie antes de programar.
3. Elige el panel. La aplicación puede ofrecer cargar el programa correspondiente. Confirma solo si quieres reemplazar el firmware actual.
4. Para guardar datos se requiere Microsoft Excel de escritorio. Los registros se guardan en `%LOCALAPPDATA%\SistemaTemperatura\Datos`.

Si falla la instalación, abre `%TEMP%\SistemaTemperatura-instalacion-v109.log` y revisa el último error. La revisión de empaquetado mantiene la ruta interna de la versión 1.0.9.

El flujo de GitHub Actions reconstruye el instalador a partir del paquete original y verifica sus archivos. Prueba instalación, reinstalación, carga de bibliotecas, ventana principal y módulos de ambos paneles. La lectura del sensor, la grabación de firmware y el registro real en Excel requieren una prueba con el equipo conectado.
