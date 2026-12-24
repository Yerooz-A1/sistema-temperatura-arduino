"""Prueba del intérprete incluido en Windows, sin programar la placa."""
import sys, importlib, runpy, os, pathlib
root = pathlib.Path(sys.executable).resolve().parent
assert sys.platform == 'win32' and sys.maxsize > 2**32
for name in ('PyQt5.QtWidgets','pyqtgraph','serial','pythoncom','xlwings','colorama','numpy',
             'serial.tools.list_ports','win32com.client','win32api','win32timezone','launcher'):
    print('Importando', name, flush=True)
    module = importlib.import_module(name)
    assert pathlib.Path(module.__file__).resolve().is_relative_to(root), module.__file__
import launcher
from PyQt5 import QtWidgets
app = QtWidgets.QApplication([])
hub = launcher.ApplicationHub()
hub.show()
app.processEvents()
assert hub.isVisible()
assert set(launcher.APP_DEFINITIONS) == {'temperatura','temperatura_humedad'}
for key,(path,cls,name) in launcher.APP_DEFINITIONS.items():
    print('Cargando',key,flush=True)
    scope = runpy.run_path(str(path),run_name=name)
    assert callable(scope[cls])
    assert (root/'firmware'/key/'firmware.hex').stat().st_size > 0
for f in ('avrdude.exe','avrdude.conf'):
    assert (root/'firmware'/'tools'/f).stat().st_size > 0
hub.close()
print('Menú y módulos comprobados. Excel y Arduino físicos requieren prueba aparte.')
