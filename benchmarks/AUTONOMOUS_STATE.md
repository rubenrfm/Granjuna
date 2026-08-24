# Autonomous optimization state

Last updated: 2026-08-23

## Current champion

Baseline V32 is frozen in `baselines/baseline_v32.py`. `submission.py` is
byte-identical to it; Baselines V31, V30 and earlier remain preserved. All 43
tests pass and modular versus frozen V32 is exact on reused seeds 229000–229001.

- SHA-256: `D2D6324515BD1C0584CDD9AE2E399D647258B89A7D669268267BC7E229563AC5`
- `TIME_EXPONENT = 2.10`
- `ANIMAL_FEED_WHEAT_SCORE_WEIGHT = 1.60`
- `FIRST_EXPANSION_MIN_DAY = 0`
- `FIRST_EXPANSION_MIN_PRODUCTIVE_TILES = 26` (no expansion)
- `ENABLE_GOOSE_BRANCH = False`
- `ENABLE_THIRD_QUADRANT = False`
- `EARLY_HIRE_FLOOR = 1`
- `MELON_PHASE_HIRE_FLOOR = 7` on days 4–8
- `ANIMAL_PHASE_HIRE_FLOOR = 8` from day 15
- `ANIMAL_PHASE_HIRE_MIN_DAY = 15`
- `ANIMAL_PHASE_HIRE_MAX_DAY = 27`
- `ANIMAL_FEED_PURCHASE_INTERVAL_HOURS = 12`
- `ANIMAL_FEED_PURCHASE_HOUR_OFFSET = 0`
- `ANIMAL_FEED_PURCHASE_MIN_DAYS_LEFT = 7`
- `ANIMAL_WHEAT_SELL_RESERVE_PER_ANIMAL = 2`
- `EARLY_PASTURE_RESERVED_TILES = 0`
- `FORCED_WHEAT_PURCHASE_LAST_DAY = -1` (no forced Wheat purchases)
- `TASK_DISTANCE_PENALTY = 50`
- `TASK_ON_TARGET_BONUS = 150`
- `GLOBAL_GREEDY_ASSIGNMENT = True`
- `ENABLE_FERTILIZER_APPLICATION = False`
- `SELL_INTERVAL_HOURS = 1`
- `SELL_MIN_SHED_TOTAL = 10`
- `SELL_MAX_UNITS_PER_ITEM = 50`
- `FERTILIZER_SELL_RESERVE = 0`
- `MAX_COWS = 16`, `EARLY_COW_CAPACITY = 8` from day 6, full capacity day 12
- Promotion Holdout: +$249.31 paired mean, +$218.20 trimmed mean, +$211 median,
  +$186.63 LCB95, 100/0 seed signs and 92% game win rate against frozen
  Baseline V31.

Frozen history:

| Champion | SHA-256 |
|---|---|
| V0 | `1C14CF63914C24465F517D893E43EC9034FC266F5248DE2821BD7042091139BE` |
| V1 | `C8E4EB59DF848C57C9CA431AE13664BF27EB1992CA7241E631351CB98A91664B` |
| V2 | `9D95B139FC053B09FE84BAD1D0AAA91CE6736A76A2395CD0AA47265370DBD175` |
| V3 | `461B1E6D9D33FFDC04FABC94D2D1B3B78B8D8379938ACF22BF34C3391392B022` |
| V4 | `72CBCEF645736C2A3E3423FF3BC4FC823EB2A32052E97EF391A17DFCC227E2A8` |
| V5 | `E404738E4854ECC550C9D0BCBB3EB49F71C36B92BC8A3AE4C7B1A7976124CE55` |
| V6 | `536B02E29EBD03EFBA7C2EB43E7050441D43611A475EDE7BD6530A907FF09132` |
| V7 | `19CE6B11B2AFABDA5191EF01B6AAE95B2AB7935B257B15B25754A94D5FE66F18` |
| V8 | `8197BA51D37A18C6A643262130FE808FB07B15EEDD61A51D48ABA0E584024BC4` |
| V9 | `62049B539FBC9D9DE65EA18B714C7FEA87B7D319070F50C03F189E5001AD3439` |
| V10 | `784C80DF3F2936ED8FADADD7498256078C5D89076AE646376ED20CE362C56336` |
| V11 | `71764DD53543990F18107E55E734A0C5AF07A430D59D28A1D4D00A0031AF6C39` |
| V12 | `D01A2D2F50B4B8E328C6102BE9E8ABDCB5DC665CC1C92CE175D392A3451AE37D` |
| V13 | `AE9F5262D341C5EF32FBE1810F801CE74581BDB687976414D108DD3C99C5CF53` |
| V14 | `713D41964CE8B718D90DEEBB06E227EE3F563A5DD0DD303BF38B0633C370F4A5` |
| V15 | `2B7D674C676F23403D14F0F559549F03F49821A1A0B7180741AB2B106C97ABB5` |
| V16 | `9A8D247A9588940C2DC791B411DDD9FBCD6CBD3E580E5A88FD341223CFEAB6A2` |
| V17 | `4A36E80CF1645A2EF5EE1FAFE27D386A33EA7593B9756F1A3105EF18E6667A39` |
| V18 | `4DFEC7136CA84D2BC200B21D8959D1656A5683ACA071BC1514D4D725B36737BC` |
| V19 | `E5E2DEC4EF1998EB4DA7DC6E81D62E7B4C10860644400865A1A810ED2A865FC5` |
| V20 | `71967F9AD71EE4ECF0A9EAFE8415430FFBD5B8EAF871110E42B937F69311BF31` |
| V21 | `36E52314FFBA2E2F297886C9948E839BB22B2948BC43852D63D9CA3419AE7707` |
| V22 | `93013E969A497C7740A00989119061F7A94395A93DD41A332B1659E9B1057C93` |
| V23 | `FB1BC1FCBC90269AB9E0F63DAD1A44B1CF7693637C84E6D28B86AE528981B4A0` |
| V24 | `B9CCB7CA3617FB5F7925E00C28F904FA39EB018CD13482F5B9C0D0982C0DCEDD` |
| V25 | `38EC8A69D004940ABB1F9EB698199E6B42B5F0AB5CC9C0655E61A2996A6F452F` |
| V26 | `1B023BC4B2480FA1F85A3E43563A2FA16695D5BD9F869FF325969114244C0C9E` |
| V27 | `C67A179869E2A54436F4843847C28ABCE09368AE2CBB0491F4C65A985C2268A5` |
| V28 | `699A37CDF9705648B14E5BF19B275BAA3FA9A534AD9FE1D5289C9ACC07763941` |
| V29 | `D6BFD907FE68DC5E12567D3422C38D954EC3CAD8F7D1A403C756CD8965560F43` |
| V30 | `51F93870C5AFB149D6FB9B4BF89E4B590ACE39A18C4A5F2168ABB3E2B3936C24` |
| V31 | `4DC04D9B6C8CB6E027ADEA228B7BCE8547E15C871B64E76A7D85F9DDA2A5863A` |
| V32 | `D2D6324515BD1C0584CDD9AE2E399D647258B89A7D669268267BC7E229563AC5` |

## Seed registry

Opened and permanently unavailable for new selection or promotion:

- 0–99: legacy benchmark work.
- 1000–1024: TRAIN shared by Economy, Land, Animals and Workers.
- 2000–2049: Economy V3 Validation.
- 3000–3099: Economy V3 Holdout.
- 5000–5049: Land V2 Validation.
- 6000–6099: Land V2 Holdout.
- 7000–7049: Animals V1 Validation.
- 8000–8099: Animals V1 Holdout.
- 9000–9049: Worker V2 Validation.
- 10000–10099: Worker V2 Holdout.
- 11000–11011: Animals V2 late Cow capacity TRAIN12; rejected and now
  diagnostic-only.
- 14000–14011: Animals V2B logistics-corrected Cow capacity TRAIN12; active
  selection data.
- 14012–14024: Animals V2B capacities 5 and 8 TRAIN25 confirmation.
- 15000–15049: Animals V2B capacity-5 Validation; passed all criteria.
- 16000–16099: Animals V2B capacity-5 Holdout; passed and promoted as V6.

The V5 radiography reuses 1000–1011 only as contaminated diagnostic data. It
cannot select or promote a policy.

Still unopened: 11012–11024, 12000–12049 and 13000–13099. They are not reused
for the logistics-corrected hypothesis so that its selection family remains
fully independent.

Provisionally reserved for Animals V2B only if the diagnostic proves prompt
placement:

- 14000–14024: TRAIN (coarse 14000–14011, confirmation through 14024).
- 15000–15049: Validation.
- 16000–16099: Holdout.
- 17000–17024: reserved for Animals V3 Cow entry-day TRAIN.
- 18000–18049: Animals V3 day-8 Validation; passed all criteria.
- 19000–19099: Animals V3 day-8 Holdout; passed and promoted as V7.
- 20000–20024: reserved for Animals V4 Cow-entry-priority TRAIN.
- 21000–21049: reserved for Animals V4 Validation.
- 22000–22099: reserved for Animals V4 Holdout.
- 23000–23024: reserved for Economy V4 Fertilizer-application TRAIN25.
- 24000–24049: Economy V4 Validation; passed.
- 25000–25099: Economy V4 Holdout; failed LCB95, no promotion.
- 26000–26024: reserved for Animals V5 incremental-Sheep TRAIN.
- 27000–27049: reserved for Animals V5 Validation.
- 28000–28099: reserved for Animals V5 Holdout.
- 29000–29024: reserved for Animals V6 V7-aware Cow-capacity TRAIN.
- 30000–30049: reserved for Animals V6 Validation.
- 31000–31099: Animals V6 capacity-7 Holdout; passed and promoted as V8.
- 32000–32011: Animals V7 Cow purchase-horizon TRAIN12; rejected.
- 32012–32024: unopened remainder of the closed Animals V7 family.
- 33000–33049: reserved for Animals V7 Validation.
- 34000–34099: reserved for Animals V7 Holdout.
- 35000–35024: Workers V3 late animal-phase hiring TRAIN; floor 5 selected.
- 36000–36049: Workers V3 Validation; passed.
- 37000–37099: Workers V3 Holdout; passed and promoted as V9.
- 38000–38024: reserved for Workers V4 animal-floor onset TRAIN.
- 39000–39049: reserved for Workers V4 Validation.
- 40000–40099: reserved for Workers V4 Holdout.
- 41000–41024: reserved for Workers V5 animal-floor end-day TRAIN.
- 42000–42049: reserved for Workers V5 Validation.
- 43000–43099: reserved for Workers V5 Holdout.
- 44000–44024: reserved for Land V4 V9-aware first-expansion TRAIN.
- 45000–45049: reserved for Land V4 Validation.
- 46000–46099: Land V4 Holdout; passed and promoted as V10.
- 47000–47024: reserved for Animals V8 V10-aware Cow capacity TRAIN.
- 48000–48049: reserved for Animals V8 Validation.
- 49000–49099: reserved for Animals V8 Holdout.
- 50000–50024: reserved for Workers V6 V11-aware late-floor TRAIN.
- 51000–51049: reserved for Workers V6 Validation.
- 52000–52099: reserved for Workers V6 Holdout.
- 53000–53024: reserved for Economy V5 Melon-score-weight TRAIN.
- 54000–54049: reserved for Economy V5 Validation.
- 55000–55099: reserved for Economy V5 Holdout.
- 56000–56024: reserved for Animals V9 V11-aware Cow-entry-day TRAIN.
- 57000–57049: reserved for Animals V9 Validation.
- 58000–58099: reserved for Animals V9 Holdout.
- 59000–59024: Animals V10 staged early-Cow capacity TRAIN.
- 60000–60049: Animals V10 Validation; passed.
- 61000–61099: Animals V10 Holdout; passed and promoted as V12.
- 62000–62024: Animals V11 full-capacity-day TRAIN.
- 63000–63049: Animals V11 Validation; passed.
- 64000–64099: Animals V11 Holdout; passed and promoted as V13.
- 65000–65024: Animals V12 V13-aware Cow-capacity TRAIN.
- 66000–66049: Animals V12 Validation; passed narrowly.
- 67000–67099: Animals V12 Holdout; failed LCB95, no promotion.
- 68000–68024: Workers V7 V13-aware late-floor TRAIN.
- 69000–69049: Workers V7 Validation; passed.
- 70000–70099: Workers V7 Holdout; passed and promoted as V14.
- 71000–71024: Animals V13 Cow-capacity/worker interaction TRAIN.
- 72000–72049: Animals V13 Validation; passed.
- 73000–73099: Animals V13 Holdout; passed and promoted as V15.
- 74000–74011: Workers V8 V15-aware late-floor TRAIN12; rejected.
- 74012–74024: unopened remainder of the closed Workers V8 family.
- 75000–75049 and 76000–76099: unopened; never used by Workers V8.
- 77000–77011: Animals V14 V15-aware early-capacity TRAIN12; rejected.
- 77012–77024: unopened remainder of the closed Animals V14 family.
- 78000–78049 and 79000–79099: unopened; never used by Animals V14.
- 80000–80011: Animals V15 V15-aware full-capacity-day TRAIN12; rejected.
- 80012–80024: unopened remainder of the closed Animals V15 family.
- 81000–81049 and 82000–82099: unopened; never used by Animals V15.
- 83000–83011: Animals V16 feed-Wheat-buffer TRAIN12; rejected.
- 83012–83024: unopened remainder of the closed Animals V16 family.
- 84000–84049 and 85000–85099: unopened; never used by Animals V16.
- 86000–86011: Animals V17 Wheat-pickup-priority TRAIN12; rejected.
- 86012–86024: unopened remainder of the closed Animals V17 family.
- 87000–87049 and 88000–88099: unopened; never used by Animals V17.
- 89000–89024: Animals V18 CARE-priority TRAIN; CARE 600 selected.
- 90000–90049: Animals V18 Validation; failed LCB95.
- 91000–91099: unopened Animals V18 Holdout; remains unavailable to Opening.
- 92000–92024: Opening V1 forced-Wheat TRAIN; no forcing selected.
- 93000–93049: Opening V1 Validation; passed.
- 94000–94099: Opening V1 Holdout; passed and promoted as V16.
- 95000–95024: reserved for Opening V2 early-worker TRAIN.
- 96000–96049: reserved for Opening V2 Validation.
- 97000–97099: reserved for Opening V2 Holdout.
- 98000–98024: reserved for Opening V3 seed-target TRAIN.
- 99000–99049: reserved for Opening V3 Validation.
- 100000–100099: reserved for Opening V3 Holdout.
- 101000–101024: Scheduler V1 distance-penalty TRAIN; penalty 15 selected.
- 102000–102049: Scheduler V1 Validation; passed.
- 103000–103099: Scheduler V1 Holdout; passed and promoted as V17.
- 104000–104011: Scheduler V2 on-target-bonus TRAIN12; rejected.
- 104012–104024: unopened remainder of closed Scheduler V2.
- 105000–105049 and 106000–106099: unopened; unavailable to other families.
- 107000–107024: Scheduler V3 global-matching TRAIN; selected.
- 108000–108049: Scheduler V3 Validation; passed.
- 109000–109099: Scheduler V3 Holdout; passed and promoted as V18.
- 110000–110024: Scheduler V4 V18-aware distance TRAIN; penalty 30 selected.
- 111000–111049: Scheduler V4 penalty-30 Validation; passed.
- 112000–112099: Scheduler V4 penalty-30 Holdout; passed and promoted V19.
- 113000–113011: Scheduler V5 V19-aware on-target-bonus TRAIN12; rejected.
- 113012–113024: unopened and closed with the rejected Scheduler V5 family.
- 114000–114049: unopened; unavailable for Scheduler V5 tuning.
- 115000–115099: unopened; unavailable for Scheduler V5 tuning.
- 116000–116024: Scheduler V6 exact-matching TRAIN25; rejected.
- 117000–117049: unopened; unavailable for Scheduler V6 tuning.
- 118000–118099: unopened; unavailable for Scheduler V6 tuning.
- 119000–119011: Scheduler V7 selected-task-worker TRAIN12; rejected.
- 119012–119024: unopened and closed with Scheduler V7.
- 120000–120049: unopened; unavailable for Scheduler V7 tuning.
- 121000–121099: unopened; unavailable for Scheduler V7 tuning.
- 122000–122011: Market V2 sale-credit TRAIN12; rejected.
- 122012–122024: unopened and closed with Market V2.
- 123000–123049: unopened; unavailable for Market V2 tuning.
- 124000–124099: unopened; unavailable for Market V2 tuning.
- 125000–125024: Economy V5 V19-aware Fertilizer TRAIN25; selected.
- 126000–126049: Economy V5 Validation; passed.
- 127000–127099: Economy V5 Holdout; passed and promoted V20.
- 128000–128024: Scheduler V8 V20-aware distance TRAIN; penalty 50 selected.
- 129000–129049: Scheduler V8 Validation; passed.
- 130000–130099: Scheduler V8 Holdout; passed and promoted V21.
- 131000–131011: Scheduler V9 V21-aware on-target TRAIN12; rejected.
- 131012–131024: unopened and closed with Scheduler V9.
- 132000–132049: unopened; unavailable for Scheduler V9 tuning.
- 133000–133099: unopened; unavailable for Scheduler V9 tuning.
- 134000–134011: Scheduler V10 V21-aware exact-matching TRAIN12; rejected.
- 134012–134024: unopened and closed with Scheduler V10.
- 135000–135049: unopened; unavailable for Scheduler V10 tuning.
- 136000–136099: unopened; unavailable for Scheduler V10 tuning.
- 137000–137011: Workers V9 V21 late-hire-start TRAIN12; rejected.
- 137012–137024: unopened and closed with Workers V9.
- 138000–138049: unopened; unavailable for Workers V9 tuning.
- 139000–139099: unopened; unavailable for Workers V9 tuning.
- 140000–140024: Market V3 V21 periodic-sale-interval TRAIN; interval 1 selected.
- 141000–141049: Market V3 Validation; passed.
- 142000–142099: Market V3 Holdout; passed and promoted V22.
- 143000–143011: Market V4 V22 sale-threshold TRAIN12; rejected.
- 143012–143024: unopened and closed with Market V4.
- 144000–144049: unopened; unavailable for Market V4 tuning.
- 145000–145099: unopened; unavailable for Market V4 tuning.
- 146000–146024: Market V5 V22 sale-batch TRAIN; batch 50 selected.
- 147000–147049: Market V5 Validation; passed.
- 148000–148099: Market V5 Holdout; passed and promoted V23.
- 149000–149024: Market V6 V23 feed-purchase-cadence TRAIN; interval 6 selected.
- 150000–150049: Market V6 Validation; passed.
- 151000–151099: Market V6 Holdout; passed and promoted V24.
- 152000–152011: Market V7 V24 feed-purchase-phase TRAIN12; rejected.
- 152012–152024: unopened and closed with Market V7.
- 153000–153049 and 154000–154099: unopened; unavailable for Market V7.
- 155000–155011: Market V8 V24-aware feed-buffer TRAIN12; rejected.
- 155012–155024: unopened and closed with Market V8.
- 156000–156049 and 157000–157099: unopened; unavailable for Market V8.
- 158000–158024: Market V9 TRAIN; horizon 5 selected.
- 159000–159049: Market V9 Validation; passed.
- 160000–160099: Market V9 Holdout; passed and promoted V25.
- 161000–161024: Crops V1 TRAIN; Wheat weight 1.60 selected.
- 162000–162049: Crops V1 Validation; passed.
- 163000–163099: Crops V1 Holdout; passed and promoted V26.
- 164000–164024: Market V10 V26-aware feed horizon TRAIN; 164000–11 opened.
- 165000–165049: reserved and closed for Market V10 Validation.
- 166000–166099: reserved and closed for Market V10 Holdout.
- 167000–167024: Market V11 Wheat-sale-reserve TRAIN; first 12 preregistered.
- 168000–168049: reserved and closed for Market V11 Validation.
- 169000–169099: reserved and closed for Market V11 Holdout.
- 170000–170024: Animals V19 early-pasture reservation TRAIN; first 12 preregistered.
- 171000–171049: reserved and closed for Animals V19 Validation.
- 172000–172099: reserved and closed for Animals V19 Holdout.
- 173000–173024: Animals V20 V27-aware Cow-capacity TRAIN; first 12 preregistered.
- 174000–174049: reserved and closed for Animals V20 Validation.
- 175000–175099: reserved and closed for Animals V20 Holdout.
- 176000–176024: Workers V10 V28-aware late-floor TRAIN; 176000–176011
  preregistered for the initial grid.
- 177000–177049: Workers V10 Validation; passed.
- 178000–178099: Workers V10 Holdout; passed and promoted V29.
- 179000–179024: Animals V21 V29-aware Cow-capacity TRAIN; 179000–179011
  preregistered for the coarse grid.
- 180000–180049: reserved for Animals V21 Validation.
- 181000–181099: reserved for Animals V21 Holdout.
- 182000–182024: Crops V2 V29-aware feed-Wheat-score TRAIN; 182000–182011
  preregistered for the initial grid.
- 183000–183049: reserved for Crops V2 Validation.
- 184000–184099: reserved for Crops V2 Holdout.
- 185000–185024: Animals V22 V29-aware Cow-purchase-horizon TRAIN; first 12
  preregistered for the initial grid.
- 186000–186049: reserved for Animals V22 Validation.
- 187000–187099: reserved for Animals V22 Holdout.
- 188000–188024: Animals V23 V29-aware full-capacity-day TRAIN; first 12
  preregistered for the initial grid.
- 189000–189049: Animals V23 Validation; passed.
- 190000–190099: Animals V23 Holdout; passed and promoted V30.
- 191000–191024: Workers V11 V30-aware late-floor onset TRAIN; first 12
  preregistered for the initial grid.
- 192000–192049: reserved for Workers V11 Validation.
- 193000–193099: reserved for Workers V11 Holdout.
- 194000–194024: Workers V12 staged Cow-shock floor TRAIN; first 12
  preregistered for the initial grid.
- 195000–195049: reserved for Workers V12 Validation.
- 196000–196099: reserved for Workers V12 Holdout.
- 197000–197024: Market V12 V30-aware feed-Wheat-buffer TRAIN; first 12
  preregistered for the initial grid.
- 198000–198049: reserved for Market V12 Validation.
- 199000–199099: reserved for Market V12 Holdout.
- 200000–200024: Market V13 V30-aware feed-purchase-cadence TRAIN; first 12
  preregistered for the initial grid.
- 201000–201049: reserved for Market V13 Validation.
- 202000–202099: Market V13 Holdout; passed and promoted V31.
- 203000–203024: Market V14 V31 feed-purchase-phase TRAIN; first 12
  preregistered for the initial grid.
- 204000–204049: reserved for Market V14 Validation.
- 205000–205099: reserved for Market V14 Holdout.
- 206000–206024: Market V15 V31 feed-purchase-horizon TRAIN; first 12
  preregistered for the initial grid.
- 207000–207049: Market V15 Validation; horizon 8 passed all six criteria.
- 208000–208099: Market V15 Holdout; failed LCB95 and rejected.
- 209000–209024: Market V16 V31-aware feed-Wheat-buffer TRAIN; first 12
  preregistered for the initial grid.
- 210000–210049: reserved for Market V16 Validation.
- 211000–211099: reserved for Market V16 Holdout.
- 212000–212024: Animals V24 V31 terminal Cow-replacement TRAIN; first 12
  preregistered for the initial grid.
- 213000–213049: reserved for Animals V24 Validation.
- 214000–214099: reserved for Animals V24 Holdout.
- 215000–215024: Animals V25 V31-aware early-Cow-capacity TRAIN; first 12
  preregistered for the initial grid.
- 216000–216049: reserved for Animals V25 Validation.
- 217000–217099: reserved for Animals V25 Holdout.
- 218000–218024: Animals V26 V31-aware Cow-branch-day TRAIN; first 12
  preregistered for the initial grid.
- 219000–219049: reserved for Animals V26 Validation.
- 220000–220099: reserved for Animals V26 Holdout.
- 221000–221024: Animals V27 V31-aware Cow-entry-priority TRAIN; first 12
  preregistered for the initial grid.
- 222000–222049: reserved for Animals V27 Validation.
- 223000–223099: reserved for Animals V27 Holdout.
- 224000–224024: Animals V28 V31 Fertilizer-collection-ablation TRAIN; first
  12 preregistered for the binary causal test.
- 225000–225049: reserved for Animals V28 Validation.
- 226000–226099: reserved for Animals V28 Holdout.
- 227000–227024: Market V17 V31 Fertilizer-sale-reserve TRAIN; first 12
  preregistered for the initial grid.
- 228000–228049: reserved for Market V17 Validation.
- 229000–229099: Market V17 Holdout; passed and promoted V32.
- 230000–230024: Animals V29 V32 Fertilizer-collection-priority TRAIN; first
  12 preregistered for the initial grid.
- 231000–231049: reserved for Animals V29 Validation.
- 232000–232099: reserved for Animals V29 Holdout.
- 233000–233024: Animals V30 V32 animal-HARVEST-priority TRAIN; first 12
  preregistered for the initial grid.
- 234000–234049: reserved for Animals V30 Validation.
- 235000–235099: reserved for Animals V30 Holdout.
- 236000 onward: virgin and unallocated.

## Current experiment

Animals V29 is closed and rejected. Animals V30 resolves priority 800 as an
interior TRAIN12 maximum: immediate neighbors 750 and 850 are lower, 900 is
also lower in every robust metric, and 1000–1200 degrade. Lock priority 800 at
SHA-256 `D94EF3C6C04D2E4B1B39C0248C692E13B57537121CA995B2FC63AB98CE8847F8`.
Reuse 233000–233011 and execute only 233012–233024 for TRAIN25. Advance only
with positive paired mean, trimmed mean and median and more positive than
negative seeds; LCB95 > 0 is strong. Validation and Holdout remain closed.

## Closed, rejected and parked lines

- Market V1: rejected; retaining premium products was catastrophic.
- Market V15, V31 feed-purchase horizon: rejected at Holdout because LCB95 was
  -$101.94 despite positive mean, robust summaries, signs and winrate.
- Market V16, V31-aware feed-Wheat buffer: rejected on TRAIN12; buffer 2 is a
  sharp optimum and every changed integer buffer loses at least $5.3k mean.
- Animals V24, terminal Cow replacement: rejected on TRAIN12; horizons 5–9 are
  exact, while lower horizons buy extra Cows without extra Milk and lose money.
- Animals V25, V31-aware early Cow capacity: rejected on TRAIN12; capacities
  8–16 are exact and every lower capacity is strongly negative.
- Animals V26, V31-aware Cow branch day: rejected on TRAIN12; days 6–11 are
  exact and day 12 is catastrophically one scheduling step too late.
- Animals V27, V31-aware Cow-entry priority: rejected on TRAIN12; 1050 is a
  sharp optimum and every tested lower or higher tier is strongly negative.
- Animals V28, Fertilizer-collection ablation: rejected on TRAIN12 at
  -$18,396.25 paired mean, -$18,974.10 LCB95 and 0/12 signs. Collection is
  causally essential despite its labor and movement cost.
- Animals V29, Fertilizer-collection priority: rejected on TRAIN12; 450 has
  positive mean/trimmed but negative median and 6/6 signs, while every other
  changed tier fails at least mean or robust metrics. Priority 500 remains.
- Market V7, six-hour feed-purchase phase: rejected on TRAIN12; phase 0 is a
  sharp optimum and every changed phase loses at least $1.1k paired mean.
- Market V8, V24-aware feed-Wheat buffer: rejected on TRAIN12; buffer 2 is a
  sharp optimum and every changed buffer loses at least $1.8k paired mean.
- Economy V2A/V2C: rejected. Economy V2B: neutral.
- Economy V3: closed and promoted as V2 (`TIME_EXPONENT = 2.10`).
- Land V1, no expansion: parked; positive mean but negative median and 12/13
  signs on TRAIN25.
- Animals V1, Goose ablation: closed and promoted as V3.
- Land V2, third-quadrant ablation: closed and promoted as V4.
- Land V3, first-expansion productive threshold: no robust plateau; parked.
- Worker V1, aggressive hiring on days 0–5: rejected because it accelerated
  low-value Wheat.
- Worker V2, floor 7 on days 4–8: closed and promoted as V5. Floor 8 is not a
  fallback candidate and must not be reopened using Validation/Holdout.
- Animals V2, naive late Cow capacity 1–4: rejected on TRAIN12; every positive
  target had negative mean/trimmed/median. The run exposed a Cow-placement bug,
  so it does not close a future logistics-corrected Cow hypothesis.
- Animals V2B, prompt Cow logistics with capacity 5: closed and promoted as V6.
- Animals V3, Cow entry eligibility day 8: closed and promoted as V7.
- Animals V7, Cow purchase horizon 9–15: rejected on TRAIN12. Horizons 9–11
  are exact controls, 12 is neutral and 13–15 are clearly harmful.
- Workers V3, late animal-phase hire floor 5: closed and promoted as V9.
- Workers V4, late-floor onset: rejected on TRAIN12; day 11 was a weak isolated
  peak with negative LCB and both lower neighbors negative.
- Workers V5, late-floor end: rejected on TRAIN12; every end before day 27 was
  negative, including 0/12 signs for days 25 and 26.
- Land V4, no expansion: closed and promoted as V10.
- Animals V8, V10-aware Cow capacity 10: closed and promoted as V11.
- Workers V6, V11-aware late-floor re-test: rejected on TRAIN12; floor 5
  remains the exact maximum and every changed floor is negative.
- Economy V5, relative Melon score weight: rejected on TRAIN12; 0.80 changed
  only three seeds with zero median, while 0.90–1.50 reproduced V11 exactly.
- Animals V9, all ten Cows from day 6: rejected on TRAIN25 despite 19/6 signs;
  six Melon-collapse seeds made LCB95 strongly negative.
- Animals V10, stage eight Cows from day 6 and restore ten on day 8: closed and
  promoted as V12.
- Animals V11, delay full Cow capacity from day 8 to day 15: closed and
  promoted as V13.
- Animals V12, raise V13 Cow capacity from 10 to 13: failed Holdout LCB95 and
  closed without promotion or neighbor rescue.
- Workers V7, raise V13 late hire floor from 5 to 7: closed and promoted as V14.
- Animals V13, combine V14's worker floor 7 with `MAX_COWS = 13`: closed and
  promoted as V15.
- Workers V8, V15-aware late-floor re-test: rejected on TRAIN12; floor 7 is
  still exact optimum and every changed floor fails the TRAIN filter.
- Workers V10, V28-aware late floor 8: closed and promoted as V29 after
  +$2,005.18 Holdout paired mean and +$1,541.01 LCB95.
- Animals V21, V29-aware mature Cow capacity: rejected on TRAIN12; capacity 16
  is the exact maximum and every changed capacity fails the TRAIN filter.
- Crops V2, V29-aware feed-Wheat score: rejected on TRAIN12; no changed weight
  has positive median or LCB95 despite weak positive means at 1.80–2.00.
- Animals V22, V29-aware Cow purchase horizon: rejected on TRAIN12; horizons
  7–14 are exact and 15 halves the herd and loses about $12.3k.
- Animals V23, Cow full-capacity day 12: closed and promoted as V30 after
  +$3,041.20 Holdout paired mean and +$2,621.17 LCB95.
- Animals V14, V15-aware early-Cow capacity: rejected on TRAIN12; capacity 8
  is a sharp optimum and every tested change is negative.
- Animals V15, V15-aware full-capacity day: rejected on TRAIN12; day 15 is a
  sharp optimum and every tested change is negative.
- Animals V16, feed-Wheat purchase buffer: rejected on TRAIN12; buffer 1 is
  non-robust and buffers 0, 3 and 4 are clearly harmful.
- Animals V17, Wheat-pickup priority: rejected on TRAIN12; every changed
  priority is catastrophic and 600 remains the only viable point.
- Animals V18, CARE priority 600: failed Validation LCB95; no Holdout and no
  promotion.
- Workers V9, advance the seven-worker late phase before day 15: rejected on
  TRAIN12. Every changed start day 9–14 is negative; day 14 alone loses all 12
  seeds, so a bounded refill window is also closed.
- Market V4, hourly-sale activation threshold: rejected on TRAIN12. Lower
  thresholds are neutral/non-robust and every value above control 10 is harmful.

## Latest findings and next action

Workers V3 generalized from +$2,612 on TRAIN25 to +$3,084 on Validation and
+$3,538 on Holdout, becoming V9. Its radiography motivated Workers V4, which
found no robust onset change. Workers V5 now varies only the last forced-hiring
day and found the complete tail necessary. Land V4 now re-evaluates first-land
capacity after V9's major workforce changes.
