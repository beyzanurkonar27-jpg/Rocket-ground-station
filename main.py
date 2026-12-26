import sys
import serial.tools.list_ports
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtWebEngineWidgets import QWebEngineView
from arayuz import Ui_MainWindow

HARITA = """
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<body style="margin:0"><div id="h" style="height:100vh"></div>
<script>
var h = L.map('h').setView([40.35, 27.97], 15);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
  {attribution: '© OpenStreetMap'}).addTo(h);
var roket = L.marker([40.35, 27.97]).addTo(h).bindTooltip('Roket');
var yuk = null;
function konum(a, b) { roket.setLatLng([a, b]); h.panTo([a, b]); }
function gorev(a, b) {
  if (!yuk) yuk = L.circleMarker([a, b], {color: 'red'}).addTo(h).bindTooltip('Görev yükü');
  yuk.setLatLng([a, b]);
}
function gorevSil() { if (yuk) { h.removeLayer(yuk); yuk = null; } }
</script></body>
"""

def basinc(h):
    return 1013.25 * (1 - h / 44330) ** 5.255

class Pencere(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.harita = QWebEngineView()
        self.harita.setHtml(HARITA, QtCore.QUrl("https://localhost/"))
        self.lblHarita.hide()
        self.haritaLayout.addWidget(self.harita)

        self.egri = self.grafikIrtifa.plot()            # roket
        self.gy_egri = self.grafikIrtifa.plot(pen='r')  # görev yükü
        self.irtifalar, self.gy_x, self.gy_irtifalar = [], [], []
        self.sifirla()

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.sahte_veri)
        self.btnYenile.clicked.connect(self.portlari_yenile)
        self.btnBaslat.clicked.connect(self.baslat)
        self.btnDurdur.clicked.connect(self.timer.stop)

    def portlari_yenile(self):
        self.cmbPort.clear()
        for port in serial.tools.list_ports.comports():
            self.cmbPort.addItem(port.device)

    def sifirla(self):
        self.t = self.h = self.v = 0
        self.enlem, self.boylam = 40.35, 27.97
        self.gy_h = None   # None = henüz ayrılmadı
        self.irtifalar.clear()
        self.gy_x.clear()
        self.gy_irtifalar.clear()
        self.egri.setData([])
        self.gy_egri.setData([], [])

    def baslat(self):
        if self.h == 0 and self.gy_h == 0:   # ikisi de indi
            self.sifirla()
            self.harita.page().runJavaScript("gorevSil()")
        self.timer.start(500)

    def roket_hareketi(self, dt):
        for _ in range(50):
            adim = dt / 50
            self.t += adim
            itki = 90 if self.t <= 3 else 0

            if self.t <= 3 or self.v > 0:
                k = 0.0046      # yükseliş
            elif self.h > 600:
                k = 0.314       # sürüklenme paraşütü
            else:
                k = 4.0         # ana paraşüt

            ivme = itki - 9.81 - k * self.v * abs(self.v) / 20
            self.v += ivme * adim
            self.h = max(0, self.h + self.v * adim)

            if self.h == 0 and self.t > 3:   # yere indi
                self.v = 0
                break

    def sahte_veri(self):
        dt = 0.5

        # Roket
        if self.t <= 3 or self.h > 0:
            self.roket_hareketi(dt)
        if self.h > 0:
            self.enlem += 0.00003
            self.boylam += 0.00005

        self.irtifalar.append(self.h)
        self.egri.setData(self.irtifalar)
        self.lblIrtifa.setText(f"{self.h:.0f}")
        self.lblHiz.setText(f"{self.v:.1f}")
        self.lblBasinc.setText(f"{basinc(self.h):.1f}")
        self.lblEnlem.setText(f"{self.enlem:.5f}")
        self.lblBoylam.setText(f"{self.boylam:.5f}")
        self.harita.page().runJavaScript(f"konum({self.enlem}, {self.boylam})")

        # Görev yükü: tepe noktasında ayrılır
        if self.gy_h is None and self.t > 3 and self.v < 0:
            self.gy_h = self.h
            self.gy_enlem, self.gy_boylam = self.enlem, self.boylam
            self.txtGelen.appendPlainText("Görev yükü ayrıldı")

        if self.gy_h is not None:
            if self.gy_h > 0:
                self.gy_h = max(0, self.gy_h - 8 * dt)
                self.gy_enlem += 0.00006
                self.gy_boylam -= 0.00002

            self.gy_x.append(len(self.irtifalar) - 1)
            self.gy_irtifalar.append(self.gy_h)
            self.gy_egri.setData(self.gy_x, self.gy_irtifalar)
            self.lblGyIrtifa.setText(f"{self.gy_h:.0f}")
            self.lblGyBasinc.setText(f"{basinc(self.gy_h):.1f}")
            self.lblGyEnlem.setText(f"{self.gy_enlem:.5f}")
            self.lblGyBoylam.setText(f"{self.gy_boylam:.5f}")
            self.harita.page().runJavaScript(f"gorev({self.gy_enlem}, {self.gy_boylam})")

        if self.h == 0 and self.gy_h == 0:
            self.timer.stop()

app = QtWidgets.QApplication(sys.argv)
pencere = Pencere()
pencere.show()
sys.exit(app.exec_())
