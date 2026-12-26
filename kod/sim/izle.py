"""Bir sürüş kaydını hareketli resme çevirir: dışarıdan görünüş, aracın kamerası, aşama ve derinlik.

    cd kod/etap1/ders14  &&  python tam_gorev.py                       (kaydı oluşturur)
    cd kod/sim           &&  python izle.py ../../build/ders14/sim_tam.jsonl      sonuç: aynı klasörde sim_tam.webp (tarayıcıda açılır)

Başka derslerin build/dersNN/sim_<ad>.jsonl kayıtları da açılır.   --adim 1.5: kaç saniyede bir kare   --boy 640: genişlik
"""
import argparse, base64, io, json, sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KOK = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(KOK / "kod" / "etap1" / "ders10")]
from goruntu import SAHNE, SAYFA, tarayici  # noqa: E402

DIS = dict(k=[-2.3, -1.5, 0.95], b=[0.55, 0.1, -0.12], a=44)             # dış kamera: aracın arkasında, biraz yukarıda
CIZ = """([d, i, t, ek, dis]) => { SAHNE3D2.ciz(d, i, 'takip', null, null, t, Object.assign({}, ek, {kam: dis})); const a = C.toDataURL('image/jpeg', 0.95);
          SAHNE3D2.ciz(d, i, 'arac', null, null, t, ek); return [a, C.toDataURL('image/jpeg', 0.95)]; }"""


def yazi_tipi(b):
    for ad in ("segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try: return ImageFont.truetype(ad, b)
        except OSError: pass
    return ImageFont.load_default(b)


def etiket(c, x, y, yazi, tip, zemin=(9, 20, 38), renk="white", saga=False):
    en = c.textlength(yazi, tip) + 24; x = x - en if saga else x
    c.rounded_rectangle([x, y, x + en, y + tip.size + 16], 9, fill=zemin); c.text((x + 12, y + 8 + tip.size / 2), yazi, renk, tip, anchor="lm"); return x + en


def kareler(satirlar, sahne, sabit, w=1280, h=720):
    from playwright.sync_api import sync_playwright
    tip, kucuk = yazi_tipi(30), yazi_tipi(22)
    with sync_playwright() as p:
        b = tarayici(p); s = b.new_page(viewport=dict(width=w, height=h)); s.goto(SAYFA.as_uri())
        s.evaluate("([s, w, h]) => { window.C = document.createElement('canvas'); document.body.appendChild(C); SAHNE3D2.kur(C, w, h, s); }", [sahne, w, h])
        for q in satirlar:
            itki = q.get("itki", {}); il, don = itki.get("ileri", 0), itki.get("donus", 0)
            ek = dict(motor=[il + don, il - don, il + don, il - don], dikey=itki.get("dikey", 0), kablosuz=True, **sabit)
            dis, ic = [Image.open(io.BytesIO(base64.b64decode(v.split(",")[1]))).convert("RGB") for v in s.evaluate(CIZ, [q["durum"], q.get("isik", 1), q["t"], ek, DIS])]
            c = ImageDraw.Draw(dis); mod = q.get("kk", {}).get("mod", "")
            x = etiket(c, 28, 26, f"{int(q['t'] // 60)}:{int(q['t'] % 60):02d}", tip)
            if mod: x = etiket(c, x + 10, 26, mod, tip, (255, 181, 71), "#0c1424")
            etiket(c, x + 10, 26, f"{q['durum']['z']:.1f} m derinde".replace(".", ","), tip); etiket(c, w - 28, 26, "SİMÜLASYON", kucuk, (120, 82, 20), "#ffd48a", True)
            if q["durum"]["z"] > 1:
                k = ImageDraw.Draw(ic)
                for a, u, en, boy, *_ in q.get("kutular", []): k.rectangle([a * w - 6, u * h - 6, (a + en) * w + 6, (u + boy) * h + 6], outline="#46e08a", width=9)
                e, y = 460, 259; dis.paste(ic.resize((e, y), Image.LANCZOS), (w - e - 28, h - y - 28)); c.rectangle([w - e - 31, h - y - 31, w - 26, h - 26], outline="#46e08a" if q.get("kutular") else "#8fb3d9", width=4)
                etiket(c, w - e - 18, h - y - 18, "OBJE BULUNDU" if q.get("kutular") else "aracın kamerası", kucuk, (22, 101, 62) if q.get("kutular") else (9, 20, 38))
            yield dis
        b.close()


def main():
    a = argparse.ArgumentParser(description="Sürüş kaydını hareketli resme çevirir"); a.add_argument("kayit", type=Path)
    a.add_argument("--adim", type=float, default=1.5); a.add_argument("--boy", type=int, default=640); a.add_argument("--fps", type=int, default=8); a = a.parse_args()
    sat = [json.loads(s) for s in a.kayit.read_text(encoding="utf-8").splitlines()]; sec, son = [], -9.0
    for q in sat:
        if q["t"] - son >= a.adim * (0.5 if q.get("kutular") else 1) - 1e-6: sec.append(q); son = q["t"]          # obje görünürken daha yavaş
    k = [f.resize((a.boy, a.boy * 9 // 16), Image.LANCZOS) for f in kareler(sec, sat[0].get("sahne", SAHNE), sat[0].get("ek", {}))]
    y = a.kayit.with_suffix(".webp"); k[0].save(y, save_all=True, append_images=k[1:], duration=1000 // a.fps, loop=0, quality=72, method=4); print(f"{y}   {len(k)} kare, {y.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
