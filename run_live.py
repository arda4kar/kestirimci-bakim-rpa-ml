"""Uctan uca SIRPM calistirma: simulator -> Bot-1 -> egitim -> saatlik canli dongu (Bot-1, tahmin, Bot-2).

Takvim (makaledeki gibi): 1-5. ay tarihsel veri + egitim, 6. ay devreye alma, 7-12. ay canli.
Faz 5/6 'surekli ogrenme': her canli ay basinda model o ana kadarki veriyle yeniden egitilir.
"""
import shutil
import time
import config as C
import db
import simulator
import bot1_veri
import bot2_uyari
import predict_engine
import train_cart

if __name__ == "__main__":
    t0 = time.time()
    shutil.rmtree(C.OUTBOX, ignore_errors=True)
    C.OUTBOX.mkdir(parents=True, exist_ok=True)
    db.reset()
    simulator.generate()
    hours = [t.strftime("%Y-%m-%d %H:%M") for t in C.op_hours()]
    m_end = lambda m: hours[m * C.HOURS_PER_MONTH - 1]

    n = bot1_veri.run(hours[0], m_end(6))
    print(f"[bot1] gecmis veri yuklendi: {n} olcum (1-6. ay)")
    train_cart.train(m_end(5), tag="ilk")
    predict_engine.reload_models()

    sent = 0
    for m in C.LIVE_MONTHS:
        if m > 7:
            train_cart.train(hours[(m - 1) * C.HOURS_PER_MONTH - 1], tag=f"ay{m}", verbose=False)
            predict_engine.reload_models()
        i0, i1 = (m - 1) * C.HOURS_PER_MONTH, m * C.HOURS_PER_MONTH
        for ts in hours[i0:i1]:
            bot1_veri.run(ts, ts)
            predict_engine.predict(ts)
            sent += bot2_uyari.run(ts)
        print(f"[canli] {m}. ay tamam, toplam e-posta: {sent}")
    print(f"[bitti] {time.time() - t0:.0f} sn")
