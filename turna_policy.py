"""Public notices and the model identity used by Turna's packaged classifiers."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path

MODEL = "BILGEM-AI/Bilge-embedding-1B"
REV = "fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"
ROOT = Path(__file__).with_name("turna_slots")
LICENSE_URL = "https://bilge.gov.tr/license"
TERMS_URL = "https://www.bilge.gov.tr/kullanici-bilgilendirme-ve-sorumluluk-metni/"
DISCLOSURE = (
    "Turna’da bir yapay zekâ modeliyle etkileşirsiniz. Yanıtları insan hazırlamaz. "
    "Öneriler yanlış, eksik, güncelliğini yitirmiş veya taraflı olabilir. "
    "Siyasi ve tarihî konulardaki çıktılar kesin olgu tespiti sayılmaz. "
    "Öneriler profesyonel veya uzman tavsiyesi yerine geçmez. "
    "Araçları ve parametreleri işlemden önce doğrulayın."
)
RESTRICTIONS = (
    "Yalnızca işlemeye yetkili olduğunuz verileri girin. Hukuka aykırı, aldatıcı, "
    "zararlı veya ayrımcı kullanım, hak ihlali ve model korumalarını aşma yasaktır. "
    "Bilge adını veya logosunu kendi markanız olarak kullanmayın. "
    "TÜBİTAK veya TÜBİTAK BİLGEM desteği ya da onayı izlenimi vermeyin."
)


def usage_notice():
    """Return a fresh, JSON-compatible disclosure for downstream applications."""
    return dict(attribution="Bilge ile geliştirilmiştir", license_url=LICENSE_URL,
                terms_url=TERMS_URL, disclosure=DISCLOSURE, restrictions=RESTRICTIONS,
                model=MODEL, revision=REV, model_license="bilge-community-1.0",
                policy=(ROOT/"ACCEPTABLE_USE.md").read_text(encoding="utf-8"),
                privacy=(ROOT/"PRIVACY.md").read_text(encoding="utf-8"))


def notice_text(full=False):
    n = usage_notice()
    lines = [f"{n['attribution']} · {LICENSE_URL}", DISCLOSURE, RESTRICTIONS, TERMS_URL]
    if full:
        lines.extend([n["policy"], n["privacy"], (ROOT/"NOTICE").read_text(encoding="utf-8")])
    return "\n".join(lines)


@lru_cache(maxsize=64)
def _sha256(path, size, mtime, ctime, inode):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def model_source():
    """Do not label vectors from a different model with the packaged revision."""
    if os.getenv("TURNA_REVISION", REV) != REV:
        raise ValueError(f"Bu Turna sürümü yalnızca {MODEL}@{REV} ile çalışır")
    source = os.getenv("TURNA_MODEL", MODEL)
    if source == MODEL and not Path(source).exists():
        return source
    folder = Path(source).expanduser().resolve()
    manifest = json.loads((ROOT/"bilge-files.json").read_text(encoding="utf-8"))
    for name, expected in manifest.items():
        file = folder/name
        if not file.is_file():
            raise ValueError(f"Yerel Bilge dosyası eksik: {name}")
        st = file.stat()
        if _sha256(file, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_ino) != expected:
            raise ValueError(f"Bilge sürümüyle uyuşmayan dosya: {name}")
    return str(folder)
