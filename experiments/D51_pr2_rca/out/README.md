# D51 / D62: the straight-cube test, summaries of its runs

**UNSCORED; diagnostic. The simulated cube was set by hand shortly before the turn, to find a cause. This is never part of a run that counts.** Runs of 2026-12-24 (decision log P-231, second start), five turns of the second practice round (PR2; that round failed, 7 of 10 tours).

The test is read in P-233 and **corrected in P-238**: the share of 0.53 holds only for the four half turns that were picked for being large. Over all recorded one-layer half turns it is about 0.25.

- Rules fixed before the run: `experiments/D62_g4_repairs/C5_X4_READINGS_BEFORE_RUN.md` (first fixed `e9c6f253`; the version here, `96befe84`, was in force for the run that is read: same turns, limits and letters, plus the repair after the failed first start, its section 10).
- The reading made from these runs: `experiments/D62_g4_repairs/results/straight_cube_reading_2026-12-24.json`, (`25e26a93`). The programs stay on the branch `g5-plan-from-camera`.

**Here:** one `summary.json` per copy, 27 in all, as the program wrote them.

| Folder | Turn | Copies |
|---|---|---|
| `D62_s28156_t4` | half | `control`, `c5_sq`, `half`, `minus_half`, `mirror`, `zero`, `x6_px` |
| `D62_s28160_t8` | half | `control`, `c5_sq`, `half`, `minus_half`, `mirror` |
| `D62_s28154_t4` | half | the same five |
| `D62_s28154_t6` | half | the same five |
| `D62_s28156_t2` | quarter (does not count) | the same five |

`control` = nothing changed; `c5_sq` = cube set straight; `half`, `minus_half`, `mirror` = crookedness times 0.5, -0.5 and -1; `zero` = edit with no change; `x6_px` = cube moved by 1e-9 m. The twist of the whole cube in the turn is `core_rot_deg` of the first entry in `moves_after_fork`. In all 27 files it equals the twist in the reading (compared 2026-12-26).

## Raw files that are not in the repository

The time series stay on the record host. The reading also uses them (pad forces, small movements before the turn), so **it cannot be made again from the summaries alone.** The run logs stay there too. The folder with `interrupted` in its name belongs to the first start, which gave no reading (P-230).

| File | Bytes | SHA-256 |
|---|---|---|
| `D62_s28154_t4/c5_sq/grip.npz` | 76,886 | `18160edc9bcd717588548cb8164545ca4e66dc2486072e8ec956b97211a1f12b` |
| `D62_s28154_t4/c5_sq/rows.npz` | 3,499,180 | `0eedbf5dea1dcad6536d548d055a6d74441e070d47aa11ce3f61cea527d04720` |
| `D62_s28154_t4/control/grip.npz` | 75,400 | `05ee16655d21997c740955b5ab3344ab7d47cd2ffb93b2ea585477fb897b98c9` |
| `D62_s28154_t4/control/rows.npz` | 3,464,952 | `0d9f0fb51d1840e941f7511809e5e034dc59bbcfd5ec3f9c84f141221cd4374e` |
| `D62_s28154_t4/half/grip.npz` | 76,338 | `564e1abf09767e1ce573bb63c76c846fbba36c96bc46cbebea7302b944149c64` |
| `D62_s28154_t4/half/rows.npz` | 3,474,335 | `38dc3cf5e2bd6aed5bb25821884d81d0079eb6b33f92d35f2f0031cb05fdaa1d` |
| `D62_s28154_t4/minus_half/grip.npz` | 76,568 | `1f44f3ca4eeb312251d642add5dfd201e90426eef3def154cf4770531ad80fa1` |
| `D62_s28154_t4/minus_half/rows.npz` | 3,442,878 | `83673df3ea9d69da906fe4232065516a415a16b46ddb0b2882b37206d2cef7e7` |
| `D62_s28154_t4/mirror/grip.npz` | 76,309 | `99c0f5d9215fd0ff8fb9ef789db65f74f485126b66bc0c1d8f050fd6c994a03c` |
| `D62_s28154_t4/mirror/rows.npz` | 3,427,442 | `df2c9f973d44e679927ab8b47c4974c8891f59da404ffbf1f812b15a875651a4` |
| `D62_s28154_t6/c5_sq/grip.npz` | 74,040 | `e944cfbeec1e7815fbf3849e601cb323f989a11a88eb1d8fa2854a5d2755661b` |
| `D62_s28154_t6/c5_sq/rows.npz` | 3,491,284 | `e55c9bab422f07a69e969c2ea49d8787f30357a1bdcae77ae6d131d9344c7c12` |
| `D62_s28154_t6/control/grip.npz` | 72,307 | `d43fe08637ba31133285409f0f00e1f7c27b2f6a42801b11f13bd8dc759cbc04` |
| `D62_s28154_t6/control/rows.npz` | 3,444,950 | `379aacdce863daf57a0dfcb39597cac963d9a948b9957dbd9071fadb2d01881d` |
| `D62_s28154_t6/half/grip.npz` | 74,194 | `67729dea2c7a65014065b850b864a552f39eb53d49047c991b715f00f700ecfd` |
| `D62_s28154_t6/half/rows.npz` | 3,471,520 | `f6d2e2b0c34dce872409a04ffd899ca7445da4044b528bacddd187082274c1b7` |
| `D62_s28154_t6/minus_half/grip.npz` | 75,389 | `693a15cf62d14fd0b55d2e99356833880f81d5523ec9328beec3b42c756a94e1` |
| `D62_s28154_t6/minus_half/rows.npz` | 3,470,382 | `7b076cb18dbfa1a8b0d02c8630cb82be6b65cff26c9cc6743256d8a51174166d` |
| `D62_s28154_t6/mirror/grip.npz` | 75,584 | `a905e9aa0f5cbdc38343fe9614a5294c8abfeba0d84e544f4ab91b40c34c2474` |
| `D62_s28154_t6/mirror/rows.npz` | 3,462,191 | `97e6a4504e404e2a09b0849ac0f875889c822593b6d2d5e8735a1365fae1fbc8` |
| `D62_s28156_t2/c5_sq/grip.npz` | 64,694 | `65b9d61e9051c3a4940875deb29db76fab56bfa30f21c049050aa803597a30d2` |
| `D62_s28156_t2/c5_sq/rows.npz` | 2,877,549 | `d55666ed336bca5bfbf187a5cecb0d8bcd6f36ad8eb2e04d701900df52514802` |
| `D62_s28156_t2/control/grip.npz` | 61,855 | `09b8b8e45a69db1b50a2f8a0636a9c3ce981d4cb96ce133cf4bc2fbb8fa58a9d` |
| `D62_s28156_t2/control/rows.npz` | 2,773,471 | `79b023cbe6ff9346f687f0c79daf0e14b68e54231ffd40b1e11fd886f24d740b` |
| `D62_s28156_t2/half/grip.npz` | 64,353 | `6554a3d69d53bf581d0a807ca96a4790908345104a1a615001924456b17627dd` |
| `D62_s28156_t2/half/rows.npz` | 2,820,394 | `deaf411291d4be42fcca8d848982278c499e2f3e091449838f21f328bcc29dde` |
| `D62_s28156_t2/minus_half/grip.npz` | 64,456 | `f190e39b0c37fd5b180b7327de5396103adfdae7d04cf1db0434feb1620c7e86` |
| `D62_s28156_t2/minus_half/rows.npz` | 2,821,561 | `8afb0468238fe4fa52e161e09427320c0f27cc1ab3a65d95f190ab9af90d34a4` |
| `D62_s28156_t2/mirror/grip.npz` | 63,875 | `4d5e42d63b1565ec86600ab71412e9c5e44e9ce7a23cd9ab0b271e4c926280f1` |
| `D62_s28156_t2/mirror/rows.npz` | 2,819,152 | `6536c01705bae44b9b9f16a7c016da1726d9a28b605fccba978656f8de7cd320` |
| `D62_s28156_t4/c5_sq/grip.npz` | 75,639 | `705033714bc3c66ca4dec89d9e4b033a2a25f1f65670c44b81743fc56258f211` |
| `D62_s28156_t4/c5_sq/rows.npz` | 3,485,491 | `2b59c66b5d810e2580b0e82778fea714c0effc8ac7647ab54904ccb8e4c03785` |
| `D62_s28156_t4/control/grip.npz` | 73,188 | `32020f76b437a550f6470b1a8778cfd5ed1f3210448bc7143dfbef8b3814c6e1` |
| `D62_s28156_t4/control/rows.npz` | 3,435,612 | `24b7603dd4b68fa3deb6678bc52aa5235f07d9901a11009581f680de0eeec297` |
| `D62_s28156_t4/half/grip.npz` | 75,170 | `343734aac6244ea7f2267beb52b9b5b3036078fe6ad74046cb4a3ca0698b49b4` |
| `D62_s28156_t4/half/rows.npz` | 3,454,976 | `bb3370e04947eba293f7207561da94b4a9e1d1e5a9a5b2b317ca2c043c796894` |
| `D62_s28156_t4/minus_half/grip.npz` | 74,870 | `8c6544624937a20d2e7b9e633842e9e70330bca7b71501bed2dbed2db66f0ebf` |
| `D62_s28156_t4/minus_half/rows.npz` | 3,456,847 | `835b3f62f6473d4beff7372842cdc558255f6cd8193505a8f964deb5b57a8388` |
| `D62_s28156_t4/mirror/grip.npz` | 74,702 | `ee4c42787124869440cc11af3286073998adb682e219386caae1d97b7277bc3b` |
| `D62_s28156_t4/mirror/rows.npz` | 3,446,833 | `02b5e9b7c9428c7225f6253568c04a72ccf8bfffdc2b6dfafa2b5e5f95806571` |
| `D62_s28156_t4/x6_px/grip.npz` | 73,184 | `b3c274c8bfaa95605db43de474f81b8f2ec2ac7eabfcba64cf8f3af2352bd04f` |
| `D62_s28156_t4/x6_px/rows.npz` | 3,439,010 | `02ed9098718c5f482f0addd3515d56d03b58116494495b86565eb2565b3d1bb9` |
| `D62_s28156_t4/zero/grip.npz` | 73,172 | `8cafa66d920a4d26ddb52c3a915599386e003acb154595708afc06df4f87082c` |
| `D62_s28156_t4/zero/rows.npz` | 3,434,530 | `1cb740ad1ff43cb87c27a1f0a79ac0a4aa5ea0c62438ecb43181e42061e3cebf` |
| `D62_s28156_t4__interrupted_20261224T172714Z/c5_sq/rows.npz` | 3,485,491 | `2b59c66b5d810e2580b0e82778fea714c0effc8ac7647ab54904ccb8e4c03785` |
| `D62_s28156_t4__interrupted_20261224T172714Z/half/rows.npz` | 3,454,976 | `bb3370e04947eba293f7207561da94b4a9e1d1e5a9a5b2b317ca2c043c796894` |
| `D62_s28160_t8/c5_sq/grip.npz` | 72,755 | `987f76039e9e0a69aed34129cd384a06f5b28d1544c06f148b5eda590b76d119` |
| `D62_s28160_t8/c5_sq/rows.npz` | 3,320,101 | `65d7535a95b4bf6524b644c2342df5fb63548f233308c38dbda69309359f3c93` |
| `D62_s28160_t8/control/grip.npz` | 71,911 | `cbfe10b9655149c95a2a3fc691572fc2ff3d5b1db9046aa19cd31bef638177a6` |
| `D62_s28160_t8/control/rows.npz` | 3,254,318 | `1029ff7c4fd3e81602db90ab14f894ea4c2ce82df591eaaa9e0a7ac9c027e188` |
| `D62_s28160_t8/half/grip.npz` | 73,014 | `d7d71ed2cf319f7a11185bb0f31abc4a600538d52c730ce6d750a13f743f4124` |
| `D62_s28160_t8/half/rows.npz` | 3,280,791 | `ae8cc618de8e1d020931d89b2195e2429d9626c7893cc054f857e86470697199` |
| `D62_s28160_t8/minus_half/grip.npz` | 72,747 | `60c76d7f484baf2882bf8b2adc642e3fd0e1b290d6b6d1d29167b753376208ea` |
| `D62_s28160_t8/minus_half/rows.npz` | 3,252,380 | `97776126006eaba6a42953ea97b7c8b130ab418dcf8a348f92500606631aaa47` |
| `D62_s28160_t8/mirror/grip.npz` | 72,844 | `5b6a8a1ca156c90c453093d9c4e5785cea3642aa3ae5cacdf1b3d15ef5236ede` |
| `D62_s28160_t8/mirror/rows.npz` | 3,245,159 | `01b8f54fa25e2c13148f0e9dacef04d92496a52b45b34c4c64d872971c845070` |
