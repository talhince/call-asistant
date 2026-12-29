"""Ses modellerini modeller/ klasorune indirir (sabit surumler). Bir kez calistirmak yeterli."""
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent / 'modeller'
AGIZ = 'https://huggingface.co/wite-tech/clarvia-tts-tiny/resolve/d31d29d60b9b363d3591e685b643ee88d9767626/'
KULAK = 'https://huggingface.co/ufakai/ufakzeka-kulak/resolve/886194bb06f71460169cd741e1fd8ed515fd9d1c/'
DOSYALAR = {
    'clarvia/LICENSE': AGIZ + 'LICENSE', 'clarvia/config.json': AGIZ + 'config.json',
    'clarvia/clarvia_speak.py': AGIZ + 'speak.py', 'clarvia/onnx/model_int8.onnx': AGIZ + 'onnx/model_int8.onnx',
    'kulak/LICENSE': KULAK + 'LICENSE', 'kulak/ATTRIBUTION.md': KULAK + 'ATTRIBUTION.md',
    **{f'kulak/{d}': KULAK + 'sherpa-onnx-tdt/' + d for d in ('encoder.int8.onnx', 'decoder.int8.onnx', 'joiner.int8.onnx', 'tokens.txt')},
}

for ad, adres in DOSYALAR.items():
    yol = KOK / ad
    if yol.exists():
        print('var     ', ad); continue
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + '.yarim')
    print('iniyor  ', ad, flush=True)
    urllib.request.urlretrieve(adres, gecici); gecici.replace(yol)
print('Modeller hazir.')
