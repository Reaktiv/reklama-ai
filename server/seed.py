"""Demo ma'lumotlar: Toshkentdagi bir nechta ruxsatnoma va taqiqlangan hudud."""
from app.db import get_conn, init_db

PERMITS = [
    ("RX-2026-0001", "Alpha Media MChJ", "Amir Temur ko'chasi 1", 41.3111, 69.2797, "billboard", "2026-01-01", "2027-12-31"),
    ("RX-2026-0002", "Beta Reklama", "Navoiy ko'chasi 12", 41.3201, 69.2605, "stand", "2026-01-01", "2027-06-30"),
    ("RX-2025-0107", "Gamma Ads", "Chilonzor 9-kvartal", 41.2856, 69.2045, "banner", "2025-01-01", "2025-12-31"),  # muddati o'tgan
]
ZONES = [("Mustaqillik maydoni (taqiqlangan)", 41.3130, 69.2690, 250)]

if __name__ == "__main__":
    init_db()
    with get_conn() as c:
        for p in PERMITS:
            c.execute("""INSERT OR IGNORE INTO permits(permit_no,owner,address,lat,lon,ad_type,valid_from,valid_until)
                         VALUES(?,?,?,?,?,?,?,?)""", p)
        if not c.execute("SELECT COUNT(*) FROM forbidden_zones").fetchone()[0]:
            c.executemany("INSERT INTO forbidden_zones(name,lat,lon,radius_m) VALUES(?,?,?,?)", ZONES)
        c.execute("INSERT OR IGNORE INTO vehicle_permits(plate,owner,valid_from,valid_until) "
                  "VALUES('01B555BB','Delta Logistika','2026-10-20','2027-10-20')")
        c.execute("INSERT OR IGNORE INTO cameras(id,name,lat,lon) VALUES('demo-cam','Demo kamera',41.3111,69.2797)")
    print("Demo ma'lumotlar qo'shildi")
