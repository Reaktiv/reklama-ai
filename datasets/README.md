# Datasetlar

Ko'cha reklamalarini aniqlovchi modelni (YOLO) o'qitishda ishlatilgan, belgilangan rasmlar.
Turlar (6 ta): `own_signboard`, `a_frame`, `sign_on_pole`, `billboard`, `vehicle_ad`, `banner`.

| Papka | Qaysi model | train | valid | test | Jami rasm |
|---|---|---:|---:|---:|---:|
| `v3-final` (Victusda `user/final`) | v3 | 158 | 18 | 20 | 196 |
| `final2` | v4, v5 | 236 | 28 | 32 | 296 |
| `final3` | v5 sozlamasi: `final2` + `synth` (o'z rasmi yo'q) | – | – | – | – |
| `final4` | v6 (`synth` bilan birga) | 335 | 40 | 58 | 433 |
| `final5` | v7 (`synth` bilan birga) | 572 | 58 | 58 + 48 (`test4`) | 736 |
| `synth` | v5–v7 uchun sun'iy rasmlar | 300 | – | – | 300 |

Papkalardagi rasmlar qisman takrorlanadi: har bir yangi dataset avvalgisini kengaytiradi.

## Ishlatish

```bash
yolo detect train data=datasets/final5/data.yaml model=yolov8s.pt
```

`data.yaml` ichidagi yo'llar shu fayl turgan papkaga nisbatan yozilgan, shuning uchun klondan keyin o'zgartirish shart emas.
`data.fixed.yaml` — xuddi shu sozlamaning nusxasi.

## Eslatma

Rasmlarning bir qismi Google Street View va Yandex panoramalaridan olingan skrinshotlar.
Ular faqat tadqiqot maqsadida ishlatilgan; huquqlari egalariga tegishli.
