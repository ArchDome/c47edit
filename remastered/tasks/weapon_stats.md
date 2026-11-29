# Weapon stats by level (installed build, 2026-11-28)

Read from each level's item definitions (`ZITEMGROUPWEAPON`). Edit with `tools/c47_set.py`.
Columns: Price, ProjectilesPerMagazine, DamageMul, Precision(deg), NearRange(m), FarRange(m), MuzzleVelocity, TimeBetweenShot, TimeReload. Rows that differ between levels are split.

| Weapon | Levels | Price | Mag | DamageMul | Precision° | NearRange m | FarRange m | MuzzleVelocity | TimeBetweenShot | TimeReload |
|---|---|---|---|---|---|---|---|---|---|---|
| CloseCombatChineseSword | C1_4 | 0.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatKnifeKitchen | C1_3, C1_4, C3_1 | 35.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatKnifeMeatCleaver | C1_4, C3_1 | 30.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatKnifeOyabun | C1_1, C1_2, C1_3, C1_4, C3_1, C4_3 | 65.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatKnifePentagon | C0_1, C1_2, C2_1, C2_2, C3_1, C4_1, C4_2, C4_3, C5_2 | 50.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatPianoWire | C0_1, C1_1, C1_2, C1_3, C1_4, C2_1, C2_2, C3_1, C4_1, C4_2, C4_3, C5_1, C5_2 | 110.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| CloseCombatStungun | C0_1, C5_1, C5_2 | 200.0 | 10 | 1.0 | 0.0 | 2.0 | 3.0 | 600 | 1.2 | 1.0 |
| GunBeretta92 | C0_1, C1_1, C1_2, C1_3, C1_4, C2_1, C2_2, C3_1, C4_1, C4_2, C4_3, C5_1, C5_2 | 475.0 | 15 | 1.0 | 0.8 | 10.0 | 50.0 | 400 | 1.9 | 1.0 |
| GunBeretta92_Silenced | C1_2, C1_3 | 775.0 | 7 | 1.5 | 0.6 | 10.0 | 50.0 | 400 | 1.9 | 1.0 |
| GunBeretta92_Silenced | C1_4, C2_1, C2_2, C3_1, C4_3 | 775.0 | 15 | 1.0 | 0.9 | 3.0 | 50.0 | 400 | 1.9 | 1.0 |
| GunDerringer | C1_4, C3_1 | 800.0 | 4 | 1.0 | 1.4 | 1.0 | 10.0 | 400 | 0.5 | 1.0 |
| GunDeserteagle | C0_1, C1_2, C1_3, C1_4, C3_1, C4_1, C4_2, C4_3, C5_1, C5_2 | 1200.0 | 7 | 1.7 | 0.6 | 30.0 | 55.0 | 500 | 2.5 | 1.0 |
| GunHardBaller | C0_1, C1_1, C1_2, C1_3, C1_4, C2_1, C2_2, C3_1, C4_1, C4_2, C4_3, C5_1, C5_2 | 550.0 | 7 | 1.5 | 0.6 | 10.0 | 50.0 | 500 | 2.0 | 1.0 |
| GunLugerP08 | C3_1 | 1000.0 | 8 | 1.0 | 1.6 | 2.0 | 45.0 | 600 | 3.0 | 1.0 |
| GunSawnOffShotgun | C1_3, C1_4, C2_1 | 200.0 | 2 | 2.0 | 2.0 | 1.0 | 12.0 | 400 | 3.0 | 4.0 |
| PoisonInjection | C5_1, C5_2 | 0.0 | 10 | 1.0 | 0.0 | 50.0 | 1000.0 | 600 | 0.5 | 1.0 |
| RifleBlowgun | C4_1, C4_2 | 0.0 | 10 | 1.0 | 2.0 | 1.0 | 30.0 | 150 | 2.0 | 2.0 |
| RifleFranchiPA3Pumpgun | C2_1, C2_2, C3_1, C5_1, C5_2 | 350.0 | 8 | 1.0 | 0.0 | 1.0 | 20.0 | 600 | 0.5 | 1.0 |
| RifleKalashnikovAK47 | C1_4, C4_1, C4_2, C4_3 | 700.0 | 30 | 1.0 | 2.0 | 10.0 | 100.0 | 500 | 0.13 | 3.0 |
| RifleKalasknikovAK103 | C0_1, C2_1, C4_1, C4_2, C4_3, C5_2 | 1300.0 | 30 | 1.0 | 1.2 | 40.0 | 140.0 | 600 | 0.1 | 2.0 |
| RifleM16A2 | C1_4, C2_2, C4_1, C4_2, C4_3, C5_1, C5_2 | 600.0 | 30 | 1.0 | 0.8 | 10.0 | 140.0 | 800 | 0.08 | 1.0 |
| RifleM60 | C1_1, C4_1, C4_2, C4_3 | 1900.0 | 50 | 2.0 | 0.7 | 100.0 | 200.0 | 1000 | 0.1 | 1.0 |
| RifleMinigun | C2_2, C4_3, C5_2 | 10750.0 | 1000 | 1.0 | 0.8 | 1000.0 | 2000.0 | 1000 | 0.01 | 1.0 |
| RiflePersuaderWood | C0_1, C1_2, C1_3, C1_4, C2_1, C2_2, C3_1, C4_1, C4_2, C4_3, C5_1, C5_2 | 285.0 | 1 | 1.0 | 0.0 | 1.0 | 18.0 | 600 | 2.0 | 1.0 |
| RifleR93Tactical | C0_1, C1_1, C1_2, C1_4, C3_1, C4_1, C4_2, C4_3, C5_2 | 1550.0 | 1 | 1.0 | 0.0 | 200.0 | 1000.0 | 600 | 2.0 | 4.0 |
| RifleWaltherWA2000 | C2_1, C2_2, C5_1, C5_2 | 9525.0 | 6 | 1.0 | 0.0 | 1000.0 | 10000.0 | 1000 | 2.0 | 5.0 |
| SubHKMP5 | C0_1, C1_2, C2_1, C2_2, C3_1, C5_1, C5_2 | 2200.0 | 30 | 1.0 | 0.3 | 8.0 | 80.0 | 600 | 0.05 | 1.0 |
| SubHKMP5SD | C2_1, C2_2, C5_2 | 2700.0 | 30 | 0.7 | 0.5 | 8.0 | 80.0 | 500 | 0.06 | 1.0 |
| SubUzi | C0_1, C1_1, C1_2, C1_3, C1_4, C2_1, C5_1, C5_2 | 900.0 | 32 | 1.0 | 1.8 | 2.0 | 40.0 | 550 | 0.08 | 1.0 |
