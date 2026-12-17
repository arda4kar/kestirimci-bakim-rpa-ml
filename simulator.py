"""Sentetik IoT sensor akisi uretici (Faz 1-2 girdisi).

Varsayimlar (raporda belirtilecek):
- Ideal aralik merkezi etrafinda AR(1) gurultu; aylik ortalama kaymasi makale Tablo 13'ten
  (kayma = 0.3 x (aylik ort. - 5 ay ort.)).
- Her makinede ayda 5 bozulma bolumu (toplam 15 ariza/ay, makaledeki "once" durumu).
  Bolum: 10-18 saat boyunca merkezden alarm esigine dogru dogrusal sapma, bolum sonu = ariza.
- Rastgele eksik olcum (NaN) ve sivri sensor hatalari eklenir.
"""
import numpy as np
import pandas as pd
import config as C


def generate() -> None:
    rng = np.random.default_rng(C.SEED)
    hours = C.op_hours()
    n = len(hours)
    rows, episodes = [], []
    phi = 0.6

    for mid, m in C.MACHINES.items():
        lo, hi = m["ideal"]
        center = (lo + hi) / 2
        t13 = np.array(m["table13"], dtype=float)
        base = np.empty(n)
        noise = np.zeros(n)
        innov_sd = m["noise_sd"] * np.sqrt(1 - phi ** 2)
        for i in range(1, n):
            noise[i] = phi * noise[i - 1] + rng.normal(0, innov_sd)
        for i in range(n):
            mo = C.month_of(i)
            drift = 0.3 * (t13[(mo - 1) % 5] - t13.mean())
            base[i] = center + drift + noise[i]

        offset = np.zeros(n)
        for mo in range(1, C.N_MONTHS + 1):
            m0 = (mo - 1) * C.HOURS_PER_MONTH
            seg = C.HOURS_PER_MONTH // C.EPISODES_PER_MACHINE_MONTH
            for e in range(C.EPISODES_PER_MACHINE_MONTH):
                d = int(rng.integers(*C.DEGRADATION_HOURS, endpoint=True))
                s = m0 + e * seg + int(rng.integers(6, seg - d - 6))
                # yon: titresim genelde artar, basinc/sicaklik iki yonlu
                p_up = {"M1_Kesme": 0.85, "M2_Pres": 0.5, "M3_Baski": 0.7}[mid]
                up = rng.random() < p_up
                target = m["alarm_high"] if up else m["alarm_low"]
                peak = (target - center) * 1.25
                ramp = peak * (np.arange(1, d + 1) / d)
                offset[s:s + d] = ramp
                episodes.append(dict(machine_id=mid, month=mo, start_ts=hours[s],
                                     fail_ts=hours[s + d - 1], duration_h=d,
                                     direction="up" if up else "down"))
        value = base + offset

        # sivri sensor hatasi ve eksik olcum
        rng_idx = rng.random(n)
        span = m["alarm_high"] - m["alarm_low"]
        glitch = rng_idx < C.GLITCH_RATE
        sign = rng.choice([-1, 1], size=n)
        value = np.where(glitch, value + sign * rng.uniform(0.7, 1.5, n) * span, value)
        value = np.where(rng.random(n) < C.NAN_RATE, np.nan, value)

        for i in range(n):
            rows.append((hours[i], C.month_of(i), mid, value[i]))

    stream = pd.DataFrame(rows, columns=["ts", "month", "machine_id", "value"])
    stream = stream.sort_values(["ts", "machine_id"]).reset_index(drop=True)
    stream["ts"] = stream["ts"].dt.strftime("%Y-%m-%d %H:%M")
    stream.to_csv(C.STREAM_CSV, index=False)
    ep = pd.DataFrame(episodes)
    ep["start_ts"] = ep["start_ts"].dt.strftime("%Y-%m-%d %H:%M")
    ep["fail_ts"] = ep["fail_ts"].dt.strftime("%Y-%m-%d %H:%M")
    ep.to_csv(C.EPISODES_CSV, index=False)
    print(f"[simulator] {len(stream)} olcum, {len(ep)} ariza bolumu uretildi")


if __name__ == "__main__":
    generate()
