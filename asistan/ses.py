"""Ajanin agzi (Clarvia tiny) ve kulagi (ufakzeka-kulak). Ikisi de bu bilgisayarda calisir."""
import sys
from pathlib import Path

import numpy as np
import sherpa_onnx

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / 'modeller' / 'clarvia'))
from clarvia_speak import ClarviaTiny  # noqa: E402

AGIZ_HIZ = 24000
KULAK_HIZ = 16000
KAZANC = 8  # model sayfasinin istedigi giris kazanci


class Agiz:
    def __init__(self):
        self.model = ClarviaTiny(threads=2)
        self.sesler = sorted(self.model.voices)

    def soyle(self, metin, ses='male_4', hiz=0.95):
        """Metni 24 kHz float32 sese cevirir."""
        return self.model.speak(metin, voice=ses, speed=hiz)


class Kulak:
    def __init__(self):
        k = KOK / 'modeller' / 'kulak'
        self.model = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(k / 'encoder.int8.onnx'), decoder=str(k / 'decoder.int8.onnx'),
            joiner=str(k / 'joiner.int8.onnx'), tokens=str(k / 'tokens.txt'),
            sample_rate=KULAK_HIZ, feature_dim=80, num_threads=2,
            decoding_method='greedy_search', model_type='nemo_transducer')

    def yaz(self, ses):
        """16 kHz mono float32 sesi yaziya cevirir."""
        akis = self.model.create_stream()
        akis.accept_waveform(KULAK_HIZ, (ses * np.float32(KAZANC)).astype(np.float32))
        self.model.decode_stream(akis)
        return akis.result.text.strip()


def ornekle(ses, eski, yeni):
    """Basit yeniden ornekleme; asagi inerken once alcak geciren suzgec."""
    if eski == yeni:
        return ses.astype(np.float32)
    if yeni < eski:
        n = 63
        t = np.arange(n) - (n - 1) / 2
        kesim = 0.45 * yeni / eski
        h = 2 * kesim * np.sinc(2 * kesim * t) * np.hamming(n)
        ses = np.convolve(ses, h / h.sum(), mode='same')
    adet = int(len(ses) * yeni / eski)
    return np.interp(np.arange(adet) * eski / yeni, np.arange(len(ses)), ses).astype(np.float32)
