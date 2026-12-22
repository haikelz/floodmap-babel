# Data build report

Built 2026-12-22.

## Rob lowland threshold

Share of desa with a recorded rob event that the lowland zone touches, and the land it flags.

| Threshold | Rob desa covered | Desa flagged | Land flagged (ha) |
| --- | --- | --- | --- |
| 1 m | 11/34 (32%) | 184 | 14,882 |
| 1.5 m | 11/34 (32%) | 184 | 15,667 |
| 2 m | 11/34 (32%) | 184 | 17,003 |
| 2.5 m | 11/34 (32%) | 187 | 20,180 |
| 3 m | 11/34 (32%) | 189 | 26,695 |
| 4 m | 19/34 (55%) | 211 | 44,693 |

Chosen threshold: **4 m**, the one that covers the most desa with recorded rob while flagging under 50,000 ha. Copernicus DEM measures roofs and treetops, so built-up riverbanks such as central Pangkalpinang sit metres above their real ground and fall outside the zone. Rob desa outside it: Air Duren, Air Salemba, Bangka Kota, Batin Tikal, Bintang, Bukitsari, Kacang Pedang, Kejaksaan, Keramat, Puput, Semabung Baru, Sempan, Sinar Manik, Sriwijaya, Tumbak Petar.

## Validation 1: hazard area against KRB 2022–2026

| Kabupaten/kota | Ours (ha) | KRB (ha) | Difference |
| --- | --- | --- | --- |
| Bangka | 104,536 | 101,643 | +2.8% |
| Bangka Barat | 98,086 | 96,755 | +1.4% |
| Bangka Selatan | 150,138 | 146,620 | +2.4% |
| Bangka Tengah | 80,922 | 79,850 | +1.3% |
| Belitung | 76,832 | 72,878 | +5.4% |
| Belitung Timur | 104,011 | 99,687 | +4.3% |
| Kota Pangkalpinang | 5,416 | 4,501 | +20.3% |
| Province | 619,942 | 601,934 | +3.0% |

## Validation 2: events

DIBI flood records in the register: 110 merged events from 110 DIBI rows. 2018 per kabupaten in the register (BPBD Provinsi counted 29): Bangka 3, Belitung 1, Bangka Selatan 4, Bangka Tengah 4, Bangka Barat 1, Belitung Timur 1, Kota Pangkalpinang 2, total 16.

## Validation 3: flood-prone desa on a layer

19 of 19 desa on BPBD flood-prone lists appear on at least one layer. Missing: none.

## Validation 4: rob

19 of 34 desa with recorded rob touch the lowland zone at 4 m. All of them are in the *Pernah kena rob* layer by construction.

## Name matching sample

Random matches from free-text sources, for a hand check.

| Source | Text | Matched desa |
| --- | --- | --- |
| dibi | Kec. Merawang, Kel. Riding Panjang, Kec. Sungailiat, Kel. Kenanga | Riding Panjang, Kenanga |
| dibi | Kel. Tanjung, Kampung Tanjung Laut, Muntok. | Tanjung |
| belitung-opendata | Kelurahan Kota | Kota |
| curated | Limbung, Tumbak Petar, Puput, Tanjung | Limbung, Tumbak Petar, Puput, Tanjung |
| dibi | Kec. Parittiga, Ds. Puput, Ds. Sekar Biru, Kec. Jebus, Ds. Sinar Manik | Puput, Sekar Biru, Sinar Manik |
| dibi | Kec. Sungai Liat, Kel. Parit Padang | Parit Padang |
| bateng-sikok | JL AIK CAUYAN KEL SIMPANG JONGKONG SIMPANG PERLANG | Simpang Perlang |
| dibi | RT 02,RT 03,RT04,RT 08 LINGKUNGAN PARIT PEKIR KEL.SUNGAILIAT KEC.SUNGA | Air Duren |
| belitung-opendata | Kelurahan Kampong Damai 30 Kk, 78 Jiwa | Kampong Damai |
| bateng-sikok | Desa Terdampak Banjir di Ke Pangkalan Baru yaitu Desa Silok, Desa Belu | Batu Belubang, Beluluk |
| dibi | Kec. Gerunggang, Kel. Bukit Sari, Kel. Air Kepala Tujuh, Kel. Tuatunu  | Gedung Nasional, Batin Tikal, Kejaksaan, Rejo Sari, Bukitsari, Tua Tunu, Kacang Pedang, Air Kepala Tujuh, Sriwijaya |
| bateng-sikok | (Desa Perlang) | Perlang |
| dibi | Desa Nibung Kec. Koba Bangka Tengah | Nibung |
| dibi | Kec. Parittiga, Ds. Puput, Ds. Sekar Biru, Ds. Kelabat | Puput, Sekar Biru, Kelabat |
| dibi | Kec.Jebus, Ds. Jebus, Ds. Tugang, Ds. Limbung, Ds. Tumbak Petar, Ds. S | Jebus, Tugang, Limbung, Tumbak Petar, Sinar Manik, Sungai Buluh, Puput |
| belitung-opendata | Desa Air Merbau | Air Merbau |
| belitung-opendata | Kelurahan Damai | Kampong Damai |
| dibi | Kec. Parittiga, Ds. Sekarbiru, Ds. Puput, Ds. Airgantang, Kec. Jebus,  | Sekar Biru, Puput, Air Gantang, Sinar Manik |
| dibi | Kec. Mendo Barat, Kel. Kece | Kace |
| curated | Sungai Padang, Sijuk | Sungai Padang |
| belitung-opendata | Desa Cerucuk | Cerucuk |
| curated | Kembiri, Membalong | Kembiri |
| dibi | Kec. Jebus, Ds. Tumbak Petar, Kec. Parit Tiga, Ds. Sinar Manik, Ds. Pu | Tumbak Petar, Sinar Manik, Puput |
| dibi | Kec. Pangkalanbaru, Kel. Dul | Dul |
| bateng-sikok | Daerah Koba yang terdampak banjir yaitu Desa Kurau dan Desa Penyak | Penyak |
| curated | Gedung Nasional, Opas Indah, Pasir Putih, Rejosari, Selindung, Pasar P | Gedung Nasional, Opas Indah, Pasir Putih, Rejo Sari, Selindung, Pasar Padi |
| dibi | Kec. Gerunggang, Kec. Girimaya, Kec. Gabek, Kec. Bukit Intan, Kec. Tam | Bukitsari, Kacang Pedang, Batin Tikal, Air Kepala Tujuh, Sriwijaya, Semabung Baru, Jerambah Gantung, Semabung Lama, Gedung Nasional, Rejo Sari, Keramat, Bintang |
| dibi | KEL.GENAS KEC.TAMAN SARI,KEL.OPAS INDAH KEC.TAMAN SARI, KEL.PASIR PUTI | Opas Indah, Pasir Putih, Rejo Sari, Gedung Nasional |
| dibi | Kec. Taman Sari, Kel. Genas, Kel. Opas Indah, Kec. Bukit Intan, Kel. P | Gedung Nasional, Opas Indah, Pasir Putih, Rejo Sari, Selindung, Kacang Pedang |
| dibi | Kec. Taman Sari, Kel. Batin Tikal, Kel Gedung Nasional, Kel. Kejaksaan | Gedung Nasional, Batin Tikal, Kejaksaan |

Unmatched names: 2. Kel. Jerambah (DIBI); Air Ruak (curated)
