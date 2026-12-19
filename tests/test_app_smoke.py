"""Uygulamanın 7 sayfasını tarayıcısız çalıştırır (streamlit.testing.AppTest). Ağ erişimi gerektirmez.

Not: AppTest.switch_page() sonrasında yalnızca sayfa betiğinin ürettiği öğeler test ağacına alınır; main.py'nin
pg.run() öncesi/sonrası bastığı başlık ve altbilgi görünmez (ilk sayfada görünür). Bu yüzden kimlik/uyarı içeriği
varsayılan sayfada, diğer sayfalar ise hatasız çalışma açısından test edilir. Başlığın her sayfadan önce basıldığı
test_compliance.py::test_her_sayfada_baslik_uyeler_danisman_uyari ile yapısal olarak doğrulanır."""
from pathlib import Path

import pytest
import yaml

st_testing = pytest.importorskip("streamlit.testing.v1")
ROOT = Path(__file__).resolve().parents[1]
META = yaml.safe_load((ROOT / "config" / "project_meta.yaml").read_text(encoding="utf-8"))
PAGES = sorted(p.name for p in (ROOT / "app" / "pages").glob("p*.py"))


def _app():
    at = st_testing.AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=300)
    return at.run()


def _text(at):
    parts = [e.value for e in at.markdown] + [e.value for e in at.info] + [e.value for e in at.caption]
    return "\n".join(str(p) for p in parts)


def test_baslik_uyeler_danisman_uyari_ve_altbilgi():
    at = _app()
    assert not at.exception, [e.message for e in at.exception]
    t = _text(at)
    assert META["title"] in t and META["course"] in t
    assert all(m in t for m in META["members"]), "tüm grup üyeleri görünmeli"
    assert "Danışman" in t and META["advisor"] in t
    assert "resmî ekspertiz" in t
    assert META["doi"] in t and META["app_url"] in t and META["repo_url"] in t


@pytest.mark.parametrize("page", PAGES)
def test_sayfa_hatasiz_calisir(page):
    at = _app()
    if page != PAGES[0]:
        at.switch_page(f"pages/{page}").run()
    assert not at.exception, [e.message for e in at.exception]
    assert len(at.subheader) >= 1, "sayfa başlığı basılmadı"
    assert not any("DEMO" in str(w.value) for w in at.warning), "uygulama DEMO moduna düştü (model/ızgara yüklenemedi)"
