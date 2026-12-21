# Oyun Doku Aracı: kod klasörü · Game Texture Tool: code folder

**[Türkçe](#türkçe) · [English](#english)**

## Türkçe

Bu klasör aracın kodunu, testlerini ve örnek dokuyu içerir. Projenin ne yaptığı, kurulum, tüm parametreler, işlem hattı ve Unity'de kullanım [kök README](../README.md#türkçe) dosyasında anlatılır. Kodun, komutların ve komut penceresi mesajlarının tamamı İngilizcedir; arayüz dili pencerenin sağ üstünden Türkçe ya da İngilizce seçilir.

Windows'ta en kolay yol, depo kökündeki `install.bat` (bir kez) ve `run.bat` dosyalarına çift tıklamaktır. Komut satırından kullanmak için komutlar bu klasörün içinden çalıştırılır:

```bash
pip install -r requirements.txt

python -m texture_tool.gui                              # sekmeli arayüz (Türkçe / İngilizce)
python -m texture_tool examples/stone.png --tile --ao   # komut satırından harita üretme
python test_operations.py                               # testler
python verify_opencv.py                                 # OpenCV ile elle yazılmış NumPy karşılaştırması
```

| Yol | İçerik |
|---|---|
| `texture_tool/operations.py` | Gri tonlama, histogram eşitleme, Gaussian, yüksek geçiren filtre, Sobel |
| `texture_tool/maps.py` | Height map, normal map, ambient occlusion |
| `texture_tool/preview.py` | Lambert aydınlatma hesapları |
| `texture_tool/gui.py` | Sekmeli masaüstü arayüzü (tkinter) |
| `texture_tool/i18n.py` | Arayüz metinleri (İngilizce ve Türkçe) |
| `texture_tool/__main__.py` | Komut satırı arayüzü |
| `test_operations.py` | Testler |
| `verify_opencv.py` | Elle yazılmış NumPy algoritmaları ve OpenCV ile karşılaştırması |
| `examples/` | Sentetik taş dokusu, üretici betik ve örnek çıktılar |

## English

This folder contains the code of the tool, its tests and the sample texture. What the project does, installation, all options, the processing pipeline and usage in Unity are described in the [root README](../README.md#english). All code, commands and console messages are in English; the interface language (English or Turkish) is chosen at the top right of the window.

On Windows the easiest way is to double-click `install.bat` (once) and `run.bat` in the repository root. To use the command line, run the commands from inside this folder:

```bash
pip install -r requirements.txt

python -m texture_tool.gui                              # tabbed interface (English / Turkish)
python -m texture_tool examples/stone.png --tile --ao   # generate maps from the command line
python test_operations.py                               # tests
python verify_opencv.py                                 # OpenCV against hand-written NumPy
```

| Path | Contents |
|---|---|
| `texture_tool/operations.py` | Grayscale, histogram equalization, Gaussian, high-pass filter, Sobel |
| `texture_tool/maps.py` | Height map, normal map, ambient occlusion |
| `texture_tool/preview.py` | Lambert lighting computations |
| `texture_tool/gui.py` | Tabbed desktop interface (tkinter) |
| `texture_tool/i18n.py` | Interface texts (English and Turkish) |
| `texture_tool/__main__.py` | Command-line interface |
| `test_operations.py` | Tests |
| `verify_opencv.py` | Hand-written NumPy algorithms and their comparison with OpenCV |
| `examples/` | Synthetic stone texture, generator script and sample outputs |
